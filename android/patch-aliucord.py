#!/usr/bin/env python3
"""Build the Satucord copies of Aliucord's runtime files, served from https://HOST/aliucord/:

  Injector.dex  - loads core from HOST/aliucord/ instead of builds.aliucord.com
  Aliucord.zip  - Aliucord core with Discord hosts (avatars, emojis, API...) pointed at HOST
  data.json     - version info the injector checks (copied from upstream)

Aliucord core replaces Discord's avatar/emoji URL code with its own copies, so patching only the
Discord APK (what the Manager fork does) isn't enough: the core is downloaded by the app at runtime.

Needs Java 17+ and the smali jars (smali, smali-baksmali, smali-dexlib2, smali-util 3.0.9, guava,
antlr-runtime 3.5.2, stringtemplate 3.2.1, jcommander) - point --jars at a folder with them, or
let it find them in ~/.gradle after building the Manager fork once.

Usage: patch-aliucord.py [--host satucord.meowed.fyi] [--out out/] [--jars DIR]
Then copy out/* to server/client/aliucord/.
"""
import argparse, glob, io, json, os, subprocess, sys, tempfile, urllib.request, zipfile

UP = "https://builds.aliucord.com"
HERE = os.path.dirname(os.path.abspath(__file__))
NEED = ["smali-3", "smali-baksmali-3", "smali-dexlib2-3", "smali-util-3", "guava-", "antlr-runtime-3",
        "stringtemplate-3", "jcommander-"]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "satucord-patch"}), timeout=120).read()


def find_jars(d):
    roots = [d] if d else [os.path.expanduser("~/.gradle/caches/modules-2/files-2.1")]
    jars = [j for r in roots for j in glob.glob(os.path.join(r, "**", "*.jar"), recursive=True) if "sources" not in j]
    out = []
    for n in NEED:
        m = sorted(j for j in jars if os.path.basename(j).startswith(n) and (n != "guava-" or "-jre" in j))
        if not m:
            sys.exit(f"missing jar {n}*  (use --jars)")
        out.append(m[-1])
    fa = [j for j in jars if os.path.basename(j).startswith("failureaccess")]
    return out + fa[-1:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="satucord.meowed.fyi")
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--jars")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    cp = os.pathsep.join(find_jars(a.jars))
    java = os.path.join(os.environ["JAVA_HOME"], "bin", "java") if os.environ.get("JAVA_HOME") else "java"
    tool = os.path.join(HERE, "HostPatch.java")
    tmp = tempfile.mkdtemp()

    def patch(src, dst):
        subprocess.check_call([java, "-cp", cp, tool, src, dst, a.host])

    data = json.loads(get(UP + "/data.json"))
    print("upstream:", data)

    inj = os.path.join(tmp, "Injector.dex")
    open(inj, "wb").write(get(UP + "/Injector.dex"))
    patch(inj, os.path.join(a.out, "Injector.dex"))

    core = zipfile.ZipFile(io.BytesIO(get(UP + "/Aliucord.zip")))
    with zipfile.ZipFile(os.path.join(a.out, "Aliucord.zip"), "w", zipfile.ZIP_DEFLATED) as out:
        for name in core.namelist():
            raw = core.read(name)
            if name.endswith(".dex"):
                src, dst = os.path.join(tmp, name), os.path.join(tmp, "patched-" + name)
                open(src, "wb").write(raw)
                patch(src, dst)
                raw = open(dst, "rb").read()
            out.writestr(name, raw)

    json.dump(data, open(os.path.join(a.out, "data.json"), "w"), indent=2)
    print("done ->", a.out)


if __name__ == "__main__":
    main()
