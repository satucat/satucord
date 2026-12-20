#!/usr/bin/env bash
# Satucord desktop installer for Linux (runs the Windows app through wine).
#   curl -fsSL https://satucord.satu.zip/installer-wine | bash   (the webview app at /installer is recommended)
# Uninstall:  curl -fsSL https://satucord.satu.zip/installer-wine | bash -s -- --uninstall
# Other server: SATUCORD_HOST=your.host  (env var, before bash)
#
# Everything lives in its own wine prefix under ~/.local/share/satucord, so it never touches
# your other wine stuff. Needs: wine (64-bit or WoW64), curl, tar, sha256sum.
set -euo pipefail

HOST="${SATUCORD_HOST:-satucord.meowed.fyi}"
VERSION="1.0.9002"
SHA256="${SATUCORD_SHA256:-bc18832b15224491053157acb26f9aa3b2ac0e7af1f0a9a370aa767f6c5196f4}"
PKG_URL="https://$HOST/install/satucord-host-$VERSION-win.tar.gz"
ICON_URL="https://$HOST/install/satucord.png"

DATA="${XDG_DATA_HOME:-$HOME/.local/share}/satucord"
PREFIX="$DATA/prefix"
BIN="$HOME/.local/bin"
DESKTOP="${XDG_DATA_HOME:-$HOME/.local/share}/applications/satucord.desktop"

say() { printf '\033[1;35m::\033[0m %s\n' "$*"; }
die() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

if [ "${1:-}" = "--uninstall" ]; then
    pkill -f "$PREFIX" 2>/dev/null || true
    rm -rf "$DATA" "$BIN/satucord" "$DESKTOP"
    say "Satucord removed."
    exit 0
fi

command -v wine >/dev/null || die "wine isn't installed. Install it first, e.g.
  Debian/Ubuntu: sudo apt install wine          Fedora: sudo dnf install wine
  Arch:          sudo pacman -S wine            NixOS:  nix profile install nixpkgs#wineWowPackages.stable"
for c in curl tar sha256sum; do command -v "$c" >/dev/null || die "$c is missing"; done

say "Satucord installer -> server: $HOST"
mkdir -p "$DATA" "$BIN" "$(dirname "$DESKTOP")"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT

say "Downloading app (~70 MB)..."
curl -fL --progress-bar -o "$tmp/pkg.tar.gz" "$PKG_URL"
echo "$SHA256  $tmp/pkg.tar.gz" | sha256sum -c --quiet - || die "checksum mismatch, not installing"
curl -fsSL -o "$DATA/satucord.png" "$ICON_URL" || true

say "Setting up wine prefix (first time takes a minute)..."
export WINEPREFIX="$PREFIX" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
wineboot -i >/dev/null 2>&1 || wine wineboot -i >/dev/null 2>&1 || true
wineserver -w 2>/dev/null || true

WUSER="$(wine cmd /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')"
[ -n "$WUSER" ] || WUSER="$USER"
UHOME="$PREFIX/drive_c/users/$WUSER"
ROOT="$UHOME/AppData/Local/Satucord"
CONF="$UHOME/AppData/Roaming/discordsatucord"

pkill -f "$ROOT" 2>/dev/null || true
rm -rf "$ROOT/app-$VERSION" "$ROOT/installer.db"
mkdir -p "$ROOT" "$CONF"
tar -xzf "$tmp/pkg.tar.gz" -C "$ROOT"

# point the app at the server (keeps any other settings already there)
python3 - "$CONF/settings.json" "$HOST" <<'PY' 2>/dev/null || printf '{\n  "WEBAPP_ENDPOINT": "https://%s",\n  "NEW_UPDATE_ENDPOINT": "https://%s/updates/",\n  "SKIP_HOST_UPDATE": true,\n  "BACKGROUND_COLOR": "#202225"\n}\n' "$HOST" "$HOST" > "$CONF/settings.json"
import json, os, sys
p, h = sys.argv[1], sys.argv[2]
s = {}
if os.path.exists(p):
    try: s = json.load(open(p))
    except Exception: s = {}
s.update({"WEBAPP_ENDPOINT": f"https://{h}", "NEW_UPDATE_ENDPOINT": f"https://{h}/updates/", "SKIP_HOST_UPDATE": True})
s.setdefault("BACKGROUND_COLOR", "#202225")
json.dump(s, open(p, "w"), indent=2)
PY

cat > "$BIN/satucord" <<EOF
#!/usr/bin/env bash
# Satucord launcher (wine). Extra args go to the app.
export WINEPREFIX="$PREFIX" WINEDEBUG=-all
cd "$ROOT/app-$VERSION"
exec wine ./Discord.exe --no-sandbox --disable-features=RendererCodeIntegrity --disable-gpu-sandbox "\$@"
EOF
chmod +x "$BIN/satucord"

cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Satucord
Comment=Satucord desktop app
Exec=$BIN/satucord
Icon=$DATA/satucord.png
Terminal=false
Categories=Network;InstantMessaging;
StartupWMClass=discord.exe
EOF

say "Installed. Run 'satucord' or find Satucord in your app menu."
case ":$PATH:" in *":$BIN:"*) ;; *) say "(add $BIN to your PATH to run 'satucord' from a terminal)";; esac
