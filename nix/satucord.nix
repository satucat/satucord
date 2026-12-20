{ lib, python3, gobject-introspection, wrapGAppsHook3, gtk3, webkitgtk_4_1, glib-networking
, makeDesktopItem, copyDesktopItems
, host ? "satucord.meowed.fyi"
}:

# Satucord for Linux: desktop/linux/satucord.py, the Satucord client in a WebKitGTK webview.
python3.pkgs.buildPythonApplication {
  pname = "satucord";
  version = "1.0.9002";
  format = "other";

  src = ../desktop;

  nativeBuildInputs = [ gobject-introspection wrapGAppsHook3 copyDesktopItems ];
  buildInputs = [ gtk3 webkitgtk_4_1 glib-networking ];
  dependencies = [ python3.pkgs.pygobject3 ];

  dontWrapGApps = true;   # wrapped once below, together with the python wrapper

  installPhase = ''
    runHook preInstall
    install -Dm755 linux/satucord.py $out/bin/satucord
    install -Dm644 satucord.png $out/share/icons/hicolor/256x256/apps/satucord.png
    runHook postInstall
  '';

  preFixup = ''
    makeWrapperArgs+=("''${gappsWrapperArgs[@]}" --set-default SATUCORD_HOST ${host})
  '';

  desktopItems = [
    (makeDesktopItem {
      name = "satucord";
      desktopName = "Satucord";
      comment = "Satucord chat (2021 revival)";
      exec = "satucord";
      icon = "satucord";
      categories = [ "Network" "InstantMessaging" "Chat" ];
      startupWMClass = "satucord";
    })
  ];

  meta = {
    description = "Satucord client (2021 revival) in a native WebKitGTK window";
    homepage = "https://github.com/satucat/satucord";
    license = lib.licenses.mit;
    platforms = lib.platforms.linux;
    mainProgram = "satucord";
  };
}
