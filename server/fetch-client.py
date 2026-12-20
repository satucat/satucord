#!/usr/bin/env python3
"""Build server/client/ : the archived July 2021 Discord web client (build 344f343)
plus the Satucord patches.

Discord's own files are NOT in this repo. This script downloads them by hash from
Discord's CDN (falls back to the Wayback Machine), then:
  1. forces the gateway to JSON (Spacebar can't decode ETF/erlpack),
  2. renames visible "Discord" to "Satucord" in the UI strings (satucord.py),
  3. copies client-overlay/ (index.html + satu-*.js) on top.

Usage: python3 fetch-client.py [--jobs 16]
Safe to re-run: files already downloaded are skipped.
"""
import argparse, concurrent.futures as cf, os, shutil, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "client")
ASSETS = os.path.join(OUT, "assets")
ENTRY = "0502214bf08b7d0fd1f9"
SOURCES = [
    "https://discord.com/assets/{}",
    "https://discordapp.com/assets/{}",
    "https://web.archive.org/web/2021id_/https://discordapp.com/assets/{}",
    "https://web.archive.org/web/2021id_/https://discord.com/assets/{}",
]
UA = {"User-Agent": "Mozilla/5.0 (satucord fetch-client)"}


def fetch(name):
    dest = os.path.join(ASSETS, name)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return name, "have"
    for src in SOURCES:
        try:
            with urllib.request.urlopen(urllib.request.Request(src.format(name), headers=UA), timeout=60) as r:
                data = r.read()
            with open(dest + ".part", "wb") as f:
                f.write(data)
            os.replace(dest + ".part", dest)
            return name, "ok"
        except Exception:
            continue
    return name, "FAILED"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=16)
    a = ap.parse_args()
    os.makedirs(ASSETS, exist_ok=True)
    names = [l.strip() for l in open(os.path.join(HERE, "assets.txt")) if l.strip()]
    failed = []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for i, (name, st) in enumerate(ex.map(fetch, names), 1):
            if st == "FAILED":
                failed.append(name)
            if i % 250 == 0 or i == len(names):
                print(f"{i}/{len(names)} assets ({len(failed)} failed)", flush=True)

    # entry bundle: JSON gateway + Satucord strings
    src = os.path.join(ASSETS, ENTRY + ".js")
    js = open(src, encoding="utf-8", newline="").read()
    old = "t.getErlpackEncoding=function(){if(i.default.embedded){"
    if old not in js:
        sys.exit("entry bundle doesn't contain the erlpack check - wrong build?")
    tmp = os.path.join(ASSETS, ENTRY + ".satu-json.js")
    open(tmp, "w", encoding="utf-8", newline="").write(js.replace(old, "t.getErlpackEncoding=function(){if(!1){"))
    subprocess.check_call([sys.executable, os.path.join(HERE, "satucord.py"), tmp,
                           os.path.join(ASSETS, ENTRY + ".satucord.js")])

    # overlay + desktop update manifest
    shutil.copytree(os.path.join(HERE, "client-overlay"), OUT, dirs_exist_ok=True)
    man = os.path.join(OUT, "updates", "distributions", "app", "manifests")
    os.makedirs(man, exist_ok=True)
    shutil.copy(os.path.join(HERE, "updates", "latest.json"), os.path.join(man, "latest"))

    if failed:
        print("could not download", len(failed), "assets (client still works if they're rare ones):")
        print("  " + "\n  ".join(failed[:20]))
    print("done ->", OUT)


if __name__ == "__main__":
    main()
