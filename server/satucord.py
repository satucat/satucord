"""Rename visible "Discord" to "Satucord" in the 2021 client's UI message catalog.
Only touches values of KEY:"text" entries and only the whole word "Discord"
(code names like DiscordNative and lowercase discord.com stay as they are).
Usage: satucord.py <in.js> [out.js]   (no out = dry run)"""
import re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ENTRY = re.compile(r'("?[A-Z][A-Z0-9_]*"?:)"((?:[^"\\]|\\.)*)"')
WORD = re.compile(r'(?<![A-Za-z_$])Discord(?![A-Za-z_$])')

s = open(sys.argv[1], encoding="utf-8", newline="").read()
hits = []

def fix(m):
    v = m.group(2)
    if not WORD.search(v):
        return m.group(0)
    hits.append((m.group(1), v))
    return m.group(1) + '"' + WORD.sub("Satucord", v) + '"'

out = ENTRY.sub(fix, s)
out = out.replace(']="Discord",', ']="Satucord",')  # connections platform label
print("entries:", len(hits), "words:", sum(len(WORD.findall(v)) for _, v in hits))
for k, v in hits[:5] + hits[-3:]:
    print("  ", k, v[:90])
print("bare values:", [k for k, v in hits if v.strip() == "Discord"][:15])
if len(sys.argv) > 2:
    open(sys.argv[2], "w", encoding="utf-8", newline="").write(out)
    print("written", sys.argv[2])
