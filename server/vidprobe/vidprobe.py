"""discord2021 vidprobe: sits between Spacebar's API and its CDN (cdn.endpointPrivate).
Spacebar only measures images, and the 2021 client won't show a video player
without width/height, so for video uploads we ffprobe the stored file and add them.
Everything else is passed through untouched."""
import http.client, http.server, json, os, subprocess, socketserver

UPSTREAM = ("spacebar", 3001)
FILES = "/files"
CACHE = "/cache"
VIDEO_EXT = {".mp4", ".webm", ".mov", ".mkv", ".m4v", ".avi"}
HOP = {"connection", "keep-alive", "transfer-encoding", "te", "trailer", "upgrade", "proxy-connection", "content-length"}


def probe(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:stream_side_data=rotation", "-of", "json", path],
            capture_output=True, timeout=30, text=True).stdout
        s = json.loads(out)["streams"][0]
        w, h = int(s["width"]), int(s["height"])
        rot = next((abs(int(d.get("rotation", 0))) for d in s.get("side_data_list", [])), 0)
        return (h, w) if rot in (90, 270) else (w, h)
    except Exception as e:
        print("probe failed", path, e, flush=True)
        return None


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def thumb(self):
        """?format=jpeg (or the 2021 image loader's ?width=&height=) on a video attachment -> first frame as a JPEG (cached)."""
        path, _, q = self.path.partition("?")
        if self.command != "GET" or not path.startswith("/attachments/") or ("format=" not in q and "width=" not in q):
            return False
        src = os.path.normpath(os.path.join(FILES, path.lstrip("/")))
        if not src.startswith(FILES + "/") or os.path.splitext(src)[1].lower() not in VIDEO_EXT or not os.path.isfile(src):
            return False
        out = os.path.join(CACHE, path.strip("/").replace("/", "_") + ".jpg")
        if not os.path.exists(out):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0", "-i", src, "-frames:v", "1", "-q:v", "4", out],
                           capture_output=True, timeout=60)
        if not os.path.exists(out):
            return False
        data = open(out, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(data)
        return True

    def handle_any(self):
        if self.thumb():
            return
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        c = http.client.HTTPConnection(*UPSTREAM, timeout=300)
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        c.request(self.command, self.path, body=body, headers=hdrs)
        r = c.getresponse()
        data = r.read()
        if self.command == "POST" and self.path.startswith("/attachments/") and r.status == 200:
            try:
                j = json.loads(data)
                if str(j.get("content_type", "")).startswith("video/") and not j.get("width"):
                    wh = probe(os.path.join(FILES, j["path"]))
                    if wh:
                        j["width"], j["height"] = wh
                        data = json.dumps(j).encode()
                        print("video", j["path"], wh, flush=True)
            except Exception as e:
                print("patch failed", e, flush=True)
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in HOP:
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = handle_any

    def log_message(self, *a):
        pass


class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


S(("0.0.0.0", 3013), H).serve_forever()
