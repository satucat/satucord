#!/usr/bin/env python3
"""Build satucord-host-1.0.9002-win.tar.gz, the payload the Windows/Linux installers download.

Starts from Discord's own signed 2021 host package (dl.discordapp.net, checked by sha256) and:
  * sets releaseChannel "satucord" -> data in %APPDATA%\\discordsatucord, never clashes with Discord
  * swaps the icon for the purple one (needs rcedit: https://github.com/electron/rcedit)
  * seeds installer.db saying the host is installed, so the updater only fetches the modules

Needs: python3, the `brotli` CLI (or `pip install brotli`), rcedit(-x64).exe (wine works on Linux).
Usage: build-host.py --rcedit path/to/rcedit-x64.exe [--out DIR]
"""
import argparse, hashlib, io, json, os, shutil, sqlite3, subprocess, sys, tarfile, tempfile, urllib.request

VERSION = (1, 0, 9002)
V = ".".join(map(str, VERSION))
URL = f"https://dl.discordapp.net/distro/app/stable/win/x86/{V}/full.distro"
SHA = "e2a01f958248b4cb21af2652bfc28ee4a4f530364acc5edf9a4db49b811247a7"
CHANNEL = "satucord"
HERE = os.path.dirname(os.path.abspath(__file__))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def unbrotli(data):
    try:
        import brotli
        return brotli.decompress(data)
    except ImportError:
        return subprocess.run(["brotli", "-d", "-c"], input=data, stdout=subprocess.PIPE, check=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rcedit", required=True)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    work = tempfile.mkdtemp(prefix="satucord-host-")
    try:
        print("downloading", URL)
        raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=300).read()
        if hashlib.sha256(raw).hexdigest() != SHA:
            sys.exit("full.distro checksum mismatch")
        tar = tarfile.open(fileobj=io.BytesIO(unbrotli(raw)))
        manifest = json.load(tar.extractfile("delta_manifest.json"))
        root = os.path.join(work, "root")
        app = os.path.join(root, f"app-{V}")
        for m in tar.getmembers():
            if m.name.startswith("files/") and m.isfile():
                dest = os.path.join(app, m.name[len("files/"):])
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as f:
                    f.write(tar.extractfile(m).read())

        with open(os.path.join(app, "resources", "build_info.json"), "w") as f:
            json.dump({"newUpdater": True, "releaseChannel": CHANNEL, "version": V}, f, indent=2)
        ico = os.path.join(HERE, "..", "satucord.ico")
        exe = os.path.join(app, "Discord.exe")
        cmd = [a.rcedit, exe, "--set-icon", ico, "--set-version-string", "FileDescription", "Satucord",
               "--set-version-string", "ProductName", "Satucord"]
        if not a.rcedit.lower().endswith(".exe") or os.name == "nt":
            subprocess.check_call(cmd)
        else:
            subprocess.check_call(["wine"] + cmd)
        shutil.copy(ico, os.path.join(app, "app.ico"))
        shutil.copy(ico, os.path.join(root, "app.ico"))

        # files we changed get their new hashes, so the updater's view matches the disk
        for rel in ("resources/build_info.json", "Discord.exe", "app.ico"):
            manifest["files"][rel] = {"New": {"Sha256": sha256(os.path.join(app, rel))}}
        host = {"name": "app", "release_channel": CHANNEL, "platform": "win", "arch": "x86"}
        record = [{"host_version": {"host": host, "version": list(VERSION)},
                   "install_state": "Installed", "distro_manifest": manifest, "modules": []}]
        db = sqlite3.connect(os.path.join(root, "installer.db"))
        db.execute("CREATE TABLE key_values (key TEXT NOT NULL PRIMARY KEY, value TEXT NOT NULL)")
        db.execute("INSERT INTO key_values VALUES (?, ?)", (f"host/app/{CHANNEL}/win/x86", json.dumps(record)))
        db.commit()
        db.close()

        out = os.path.join(a.out, f"satucord-host-{V}-win.tar.gz")
        with tarfile.open(out, "w:gz") as t:
            for name in sorted(os.listdir(root)):
                t.add(os.path.join(root, name), arcname=name)
        print(out, sha256(out))
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
