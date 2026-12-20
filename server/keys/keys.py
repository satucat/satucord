"""discord2021 invite keys.
- POST /api/v9/auth/register (nginx sends signups here): needs a valid `invite_key`,
  uses it up, then forwards the signup to Spacebar (refunds the use if Spacebar refuses).
- /keys: key manager page; /keys/api/*: list/create/delete, only for ADMIN_IDS
  (checked by asking Spacebar who the caller's token belongs to)."""
import http.client, http.server, json, os, re, secrets, socketserver, threading, time

UPSTREAM = ("spacebar", 3001)
DB = "/data/keys.json"
ADMINS = set(os.environ.get("ADMIN_IDS", "").split(","))
LOCK = threading.Lock()
PAGE = open("/app/keys.html", "rb").read()


def load():
    try:
        return json.load(open(DB))
    except FileNotFoundError:
        return {"keys": {}}


def save(d):
    tmp = DB + ".tmp"
    json.dump(d, open(tmp, "w"), indent=2)
    os.replace(tmp, DB)


MSG_PATH = re.compile(r"^/api(/v\d+)?(/channels/\d+/messages)$")
NUM_REF = re.compile(rb'("(?:guild_id|channel_id|message_id)"\s*:\s*)(\d{15,20})(?=\s*[,}])')


def upstream(method, path, body=None, headers=None):
    c = http.client.HTTPConnection(*UPSTREAM, timeout=60)
    c.request(method, path, body=body, headers=headers or {})
    r = c.getresponse()
    return r.status, r.getheader("Content-Type") or "application/json", r.read()


def key_error(msg):
    return 400, {"code": 50035, "message": msg, "satu_key_error": msg,
                 "errors": {"invite_key": {"_errors": [{"code": "INVITE_KEY", "message": msg}]}}}


def new_key():
    a = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "-".join("".join(secrets.choice(a) for _ in range(4)) for _ in range(3))


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self, status, body, ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def admin(self):
        tok = self.headers.get("Authorization", "")
        if not tok:
            return None
        st, _, b = upstream("GET", "/api/v9/users/@me", headers={"Authorization": tok})
        if st != 200:
            return None
        u = json.loads(b)
        return u if u.get("id") in ADMINS else None

    def do_GET(self):
        p = self.path.split("?")[0].rstrip("/")
        if p == "/keys":
            return self.reply(200, PAGE, "text/html; charset=utf-8")
        if p == "/keys/api/list":
            u = self.admin()
            if not u:
                return self.reply(403, {"message": "Only the server owner can manage invite keys"})
            d = load()
            return self.reply(200, {"me": u["username"], "keys": d["keys"]})
        self.reply(404, {"message": "Not found"})

    def do_POST(self):
        p = self.path.split("?")[0]
        raw = self.body()
        if p.endswith("/auth/register"):
            return self.register(raw)
        if MSG_PATH.match(p):
            return self.message(p, raw)
        if p.startswith("/keys/api/"):
            u = self.admin()
            if not u:
                return self.reply(403, {"message": "Only the server owner can manage invite keys"})
            try:
                j = json.loads(raw or b"{}")
            except ValueError:
                return self.reply(400, {"message": "Bad JSON"})
            with LOCK:
                d = load()
                if p == "/keys/api/create":
                    uses = max(1, min(int(j.get("max_uses") or 1), 1000))
                    count = max(1, min(int(j.get("count") or 1), 50))
                    made = []
                    for _ in range(count):
                        k = new_key()
                        d["keys"][k] = {"max_uses": uses, "used_by": [], "note": str(j.get("note") or "")[:100],
                                        "created": int(time.time())}
                        made.append(k)
                    save(d)
                    return self.reply(200, {"created": made})
                if p == "/keys/api/delete":
                    d["keys"].pop(str(j.get("key")), None)
                    save(d)
                    return self.reply(200, {"ok": True})
        self.reply(404, {"message": "Not found"})

    def message(self, path, raw):
        """POST /channels/ID/messages pass-through. The 2021 Android app sends message_reference ids
        as JSON numbers; Spacebar compares them to its string ids with !== and rejects every reply
        ("You can only reference messages from this guild"). Turn them into strings."""
        ct = self.headers.get("Content-Type", "")
        if ct.startswith("application/json"):
            try:
                j = json.loads(raw)
                ref = j.get("message_reference")
                if isinstance(ref, dict):
                    for k in ("guild_id", "channel_id", "message_id"):
                        if isinstance(ref.get(k), int):
                            ref[k] = str(ref[k])
                raw = json.dumps(j).encode()
            except ValueError:
                pass
        else:  # multipart upload: same fix inside payload_json
            raw = NUM_REF.sub(rb'\1"\2"', raw)
        fwd = {"Content-Type": ct} if ct else {}
        for h in ("Authorization", "X-Forwarded-For", "User-Agent", "X-Super-Properties", "X-Fingerprint",
                  "Accept-Language", "X-Discord-Locale", "X-Debug-Options"):
            if self.headers.get(h):
                fwd[h] = self.headers[h]
        try:
            st, rct, b = upstream("POST", "/api/v9" + MSG_PATH.match(path).group(2), raw, fwd)
        except Exception as e:
            st, rct, b = 502, "application/json", json.dumps({"message": str(e)}).encode()
        self.reply(st, b, rct)

    def register(self, raw):
        try:
            j = json.loads(raw)
        except ValueError:
            return self.reply(*key_error("Bad signup data"))
        key = str(j.pop("invite_key", "") or "").strip().upper()
        # the 2021 client sends fields Spacebar's schema refuses (phone_token, guild_template_code,
        # nulls) and a blank email; drop them (the fake-email trigger fills email in)
        j = {k: v for k, v in j.items() if v is not None and k not in ("phone_token", "guild_template_code")}
        if not str(j.get("email", "")).strip():
            j.pop("email", None)
        if not key:
            return self.reply(*key_error("You need an invite key to sign up"))
        with LOCK:
            d = load()
            k = d["keys"].get(key)
            if not k:
                return self.reply(*key_error("That invite key doesn't exist"))
            if len(k["used_by"]) >= k["max_uses"]:
                return self.reply(*key_error("That invite key has been used up"))
            k["used_by"].append({"username": str(j.get("username", ""))[:40], "at": int(time.time())})
            save(d)
        fwd = {"Content-Type": "application/json"}
        for h in ("X-Forwarded-For", "User-Agent", "X-Super-Properties", "X-Fingerprint", "Accept-Language"):
            if self.headers.get(h):
                fwd[h] = self.headers[h]
        try:
            st, ct, b = upstream("POST", "/api/v9/auth/register", json.dumps(j).encode(), fwd)
        except Exception as e:
            st, ct, b = 502, "application/json", json.dumps({"message": str(e)}).encode()
        if st != 200:
            with LOCK:  # signup failed: give the use back
                d = load()
                if key in d["keys"] and d["keys"][key]["used_by"]:
                    d["keys"][key]["used_by"].pop()
                    save(d)
        self.reply(st, b, ct)

    def log_message(self, *a):
        pass


class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


S(("0.0.0.0", 3014), H).serve_forever()
