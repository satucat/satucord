#!/usr/bin/env bash
# Satucord for Linux: native app (WebKitGTK webview, no wine, no Electron).
#   curl -fsSL https://satucord.satu.zip/installer | bash
# Uninstall:  curl -fsSL https://satucord.satu.zip/installer | bash -s -- --uninstall
# Other server: SATUCORD_HOST=your.host (env var, before bash) - it's baked into the launcher.
set -euo pipefail

HOST="${SATUCORD_HOST:-satucord.meowed.fyi}"
SRC="https://$HOST/install"
APP="${XDG_DATA_HOME:-$HOME/.local/share}/satucord"
BIN="$HOME/.local/bin"
DESKTOP="${XDG_DATA_HOME:-$HOME/.local/share}/applications/satucord.desktop"

say() { printf '\033[1;35m::\033[0m %s\n' "$*"; }
die() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

if [ "${1:-}" = "--uninstall" ]; then
    rm -rf "$APP" "$BIN/satucord" "$DESKTOP"
    say "Satucord removed. Your login/cache are in ~/.local/share/satucord-webview and ~/.cache/satucord-webview (delete them to wipe)."
    exit 0
fi

command -v python3 >/dev/null || die "python3 is missing"
command -v curl >/dev/null || die "curl is missing"

have_webkit() {
    python3 - <<'PY' 2>/dev/null
import gi
gi.require_version("Gtk", "3.0")
for v in ("4.1", "4.0"):
    try:
        gi.require_version("WebKit2", v); break
    except ValueError: pass
else: raise SystemExit(1)
from gi.repository import Gtk, WebKit2
PY
}

if ! have_webkit; then
    if   command -v apt-get >/dev/null; then pkgs="python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1"; cmd="sudo apt-get install -y $pkgs"
    elif command -v pacman  >/dev/null; then pkgs="python-gobject webkit2gtk-4.1";               cmd="sudo pacman -S --needed --noconfirm $pkgs"
    elif command -v dnf     >/dev/null; then pkgs="python3-gobject webkit2gtk4.1";               cmd="sudo dnf install -y $pkgs"
    elif command -v zypper  >/dev/null; then pkgs="python3-gobject typelib-1_0-WebKit2-4_1";     cmd="sudo zypper install -y $pkgs"
    else die "Satucord needs PyGObject + WebKitGTK (webkit2gtk 4.1). Install them with your package manager and rerun."
    fi
    say "Satucord needs WebKitGTK + PyGObject. Installing: $pkgs"
    say "(you may be asked for your password)"
    if [ -r /dev/tty ]; then $cmd </dev/tty || die "install failed; run manually: $cmd"
    else die "run this first, then rerun the installer:  $cmd"; fi
    # Ubuntu 20.04 and older only have webkit2 4.0
    if ! have_webkit && command -v apt-get >/dev/null; then sudo apt-get install -y gir1.2-webkit2-4.0 </dev/tty || true; fi
    have_webkit || die "WebKitGTK still not usable from python3 - check the packages above."
fi

say "Installing Satucord (server: $HOST)"
mkdir -p "$APP" "$BIN" "$(dirname "$DESKTOP")"
curl -fsSL -o "$APP/satucord.py.new" "$SRC/satucord.py"
curl -fsSL -o "$APP/satucord.png" "$SRC/satucord.png" || true
python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$APP/satucord.py.new" || die "downloaded app looks broken"
mv "$APP/satucord.py.new" "$APP/satucord.py"

cat > "$BIN/satucord" <<EOF
#!/bin/sh
# Satucord launcher. SATUCORD_SOFTWARE=1 for software rendering, SATUCORD_DEVTOOLS=1 for the inspector.
export SATUCORD_HOST="\${SATUCORD_HOST:-$HOST}"
exec python3 "$APP/satucord.py" "\$@"
EOF
chmod +x "$BIN/satucord"

cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Satucord
Comment=Satucord chat (2021 revival)
Exec=$BIN/satucord
Icon=$APP/satucord.png
Terminal=false
Categories=Network;InstantMessaging;Chat;
StartupWMClass=satucord
EOF
command -v update-desktop-database >/dev/null && update-desktop-database "$(dirname "$DESKTOP")" 2>/dev/null || true

say "Installed. Open Satucord from your app menu, or run 'satucord'."
case ":$PATH:" in *":$BIN:"*) ;; *) say "(add $BIN to your PATH to run 'satucord' from a terminal)";; esac
