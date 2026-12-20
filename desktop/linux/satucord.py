#!/usr/bin/env python3
"""Satucord for Linux: the Satucord client in a native WebKitGTK webview window.

No wine, no Electron: uses the system's WebKitGTK (webkit2gtk 4.1, or 4.0 on older distros)
through PyGObject. Logins, settings and cache persist in ~/.local/share/satucord-webview.

Environment:
  SATUCORD_HOST=your.host   use another Satucord server
  SATUCORD_SOFTWARE=1       software rendering (for broken GPU drivers)
  SATUCORD_DEVTOOLS=1       enable the web inspector (right click > Inspect, or F12)
"""
import json, os, sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
for _v in ("4.1", "4.0"):
    try:
        gi.require_version("WebKit2", _v)
        break
    except ValueError:
        pass
else:
    sys.exit("Satucord needs WebKitGTK for GTK 3 (webkit2gtk 4.1 or 4.0) and PyGObject.\n"
             "  Debian/Ubuntu: sudo apt install python3-gi gir1.2-webkit2-4.1\n"
             "  Arch:          sudo pacman -S python-gobject webkit2gtk-4.1\n"
             "  Fedora:        sudo dnf install python3-gobject webkit2gtk4.1")
from gi.repository import Gdk, Gio, GLib, Gtk, WebKit2  # noqa: E402

HOST = os.environ.get("SATUCORD_HOST", "satucord.meowed.fyi")
START = f"https://{HOST}/app"
# the 2021 client was built and tested against Chrome; present as a Chrome of its era
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/91.0.4472.164 Safari/537.36")
DATA = os.path.join(GLib.get_user_data_dir(), "satucord-webview")
CACHE = os.path.join(GLib.get_user_cache_dir(), "satucord-webview")
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = next((p for p in (os.path.join(HERE, "satucord.png"),
                         os.path.join(HERE, "..", "share", "icons", "hicolor", "256x256", "apps", "satucord.png"))
             if os.path.exists(p)), None)
STATE = os.path.join(DATA, "window.json")


def is_ours(uri):
    host = GLib.Uri.parse(uri, GLib.UriFlags.NONE).get_host() if uri else None
    return host == HOST


def open_external(uri):
    try:
        Gio.AppInfo.launch_default_for_uri(uri, None)
    except GLib.Error as e:
        print("satucord: couldn't open", uri, e.message, file=sys.stderr)


def make_context():
    """A WebContext that keeps logins in DATA. Newer WebKitGTK builds (e.g. Arch) can't construct
    WebsiteDataManager from keyword arguments through PyGObject, so fall back step by step; the last
    resort is the default context, which stores data under ~/.local/share/<prgname>."""
    try:
        dm = WebKit2.WebsiteDataManager(base_data_directory=DATA, base_cache_directory=CACHE)
        return WebKit2.WebContext.new_with_website_data_manager(dm)
    except Exception as e:
        print("satucord: custom data dir unavailable (%s), using the default one" % e, file=sys.stderr)
    return WebKit2.WebContext.get_default()


class Satucord(Gtk.Window):
    def __init__(self):
        super().__init__()
        self.set_title("Satucord")
        os.makedirs(DATA, exist_ok=True)
        os.makedirs(CACHE, exist_ok=True)
        if ICON:
            self.set_icon_from_file(ICON)
        st = self.load_state()
        self.set_default_size(st.get("w", 1280), st.get("h", 800))
        if st.get("max"):
            self.maximize()

        ctx = make_context()
        try:
            ctx.get_cookie_manager().set_persistent_storage(
                os.path.join(DATA, "cookies.sqlite"), WebKit2.CookiePersistentStorage.SQLITE)
        except Exception as e:
            print("satucord: cookie storage:", e, file=sys.stderr)
        ctx.set_spell_checking_enabled(True)
        ctx.connect("download-started", self.on_download)

        s = WebKit2.Settings.new()
        s.set_user_agent(UA)
        for prop, val in (("enable-developer-extras", bool(os.environ.get("SATUCORD_DEVTOOLS"))),
                          ("enable-webgl", True), ("enable-smooth-scrolling", True),
                          ("javascript-can-access-clipboard", True), ("enable-media-stream", False),
                          ("enable-write-console-messages-to-stdout", bool(os.environ.get("SATUCORD_DEVTOOLS")))):
            try:
                s.set_property(prop, val)
            except TypeError:
                pass
        if os.environ.get("SATUCORD_SOFTWARE"):
            s.set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)

        self.view = WebKit2.WebView.new_with_context(ctx)
        self.view.set_settings(s)
        self.view.connect("decide-policy", self.on_policy)
        self.view.connect("permission-request", self.on_permission)
        self.view.connect("web-process-terminated", lambda v, r: v.reload())
        self.view.connect("context-menu", self.on_context_menu)
        self.add(self.view)

        self.connect("key-press-event", self.on_key)
        self.connect("configure-event", self.on_configure)
        self.connect("window-state-event", self.on_state)
        self.connect("destroy", self.on_destroy)
        self.view.load_uri(START)

    # links: Satucord pages stay in the app, everything else opens in the default browser
    def on_policy(self, view, decision, kind):
        if kind in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION, WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
            uri = decision.get_navigation_action().get_request().get_uri()
            if uri.startswith(("http://", "https://")) and not is_ours(uri):
                open_external(uri)
                decision.ignore()
                return True
            if kind == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
                view.load_uri(uri)
                decision.ignore()
                return True
        return False

    def on_permission(self, view, req):
        if isinstance(req, WebKit2.NotificationPermissionRequest):
            req.allow()
        else:
            req.deny()
        return True

    def on_context_menu(self, view, menu, event, hit):
        # keep only useful entries (copy/paste/link/spelling); no "Inspect" unless devtools
        if os.environ.get("SATUCORD_DEVTOOLS"):
            return False
        for item in list(menu.get_items()):
            if item.get_stock_action() in (WebKit2.ContextMenuAction.INSPECT_ELEMENT,
                                           WebKit2.ContextMenuAction.GO_BACK,
                                           WebKit2.ContextMenuAction.GO_FORWARD,
                                           WebKit2.ContextMenuAction.STOP,
                                           WebKit2.ContextMenuAction.RELOAD):
                menu.remove(item)
        return False

    def on_download(self, ctx, download):
        def dest(dl, name):
            folder = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~")
            base, ext = os.path.splitext(os.path.basename(name) or "download")
            path, n = os.path.join(folder, base + ext), 1
            while os.path.exists(path):
                path, n = os.path.join(folder, f"{base} ({n}){ext}"), n + 1
            dl.set_destination(GLib.filename_to_uri(path, None))
            return True
        download.connect("decide-destination", dest)

    def on_key(self, win, ev):
        ctrl = ev.state & Gdk.ModifierType.CONTROL_MASK
        k = Gdk.keyval_name(ev.keyval)
        if ctrl and k in ("plus", "equal", "KP_Add"):
            self.view.set_zoom_level(min(self.view.get_zoom_level() + 0.1, 3))
        elif ctrl and k in ("minus", "KP_Subtract"):
            self.view.set_zoom_level(max(self.view.get_zoom_level() - 0.1, 0.3))
        elif ctrl and k in ("0", "KP_0"):
            self.view.set_zoom_level(1)
        elif (ctrl and k in ("r", "R")) or k == "F5":
            self.view.reload()
        elif k == "F12" and os.environ.get("SATUCORD_DEVTOOLS"):
            self.view.get_inspector().show()
        else:
            return False
        return True

    def load_state(self):
        try:
            return json.load(open(STATE))
        except Exception:
            return {}

    def on_configure(self, win, ev):
        if not self.is_maximized():
            self._size = self.get_size()
        return False

    def on_state(self, win, ev):
        self._max = bool(ev.new_window_state & Gdk.WindowState.MAXIMIZED)
        return False

    def on_destroy(self, *_):
        w, h = getattr(self, "_size", self.get_size())
        try:
            json.dump({"w": w, "h": h, "max": getattr(self, "_max", False)}, open(STATE, "w"))
        except OSError:
            pass
        Gtk.main_quit()


def main():
    GLib.set_prgname("satucord")      # matches StartupWMClass in satucord.desktop
    GLib.set_application_name("Satucord")
    Satucord().show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
