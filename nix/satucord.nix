{ lib, stdenvNoCC, fetchurl, writeShellApplication, makeDesktopItem, symlinkJoin
, wineWowPackages, coreutils, gnutar, gzip
, host ? "satucord.meowed.fyi"
}:

let
  version = "1.0.9002";

  # The host package the installers use: Discord's own 1.0.9002 host, re-channelled to
  # "satucord" with the purple icon (see desktop/build/build-host.py).
  pkg = fetchurl {
    url = "https://${host}/install/satucord-host-${version}-win.tar.gz";
    sha256 = "bc18832b15224491053157acb26f9aa3b2ac0e7af1f0a9a370aa767f6c5196f4";
  };

  icon = ../desktop/satucord.png;

  wine = wineWowPackages.stable;

  # The app writes into its own folder (updater state + modules), so it runs from a copy
  # in a per-user wine prefix; the copy is refreshed whenever the package changes.
  launcher = writeShellApplication {
    name = "satucord";
    runtimeInputs = [ wine coreutils gnutar gzip ];
    text = ''
      data="''${XDG_DATA_HOME:-$HOME/.local/share}/satucord"
      export WINEPREFIX="$data/prefix" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
      if [ ! -d "$WINEPREFIX/drive_c" ]; then
        echo "satucord: creating wine prefix (first run takes a minute)..."
        wineboot -i >/dev/null 2>&1 || true
        wineserver -w || true
      fi
      wuser="$(wine cmd /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')"
      [ -n "$wuser" ] || wuser="$USER"
      root="$WINEPREFIX/drive_c/users/$wuser/AppData/Local/Satucord"
      conf="$WINEPREFIX/drive_c/users/$wuser/AppData/Roaming/discordsatucord"
      mkdir -p "$root" "$conf"
      if [ "$(cat "$root/.nix-pkg" 2>/dev/null)" != "${pkg}" ]; then
        rm -rf "$root/app-${version}" "$root/installer.db"
        tar -xzf ${pkg} -C "$root"
        chmod -R u+w "$root"
        echo "${pkg}" > "$root/.nix-pkg"
      fi
      if [ ! -f "$conf/settings.json" ]; then
        printf '{\n  "WEBAPP_ENDPOINT": "https://%s",\n  "NEW_UPDATE_ENDPOINT": "https://%s/updates/",\n  "SKIP_HOST_UPDATE": true,\n  "BACKGROUND_COLOR": "#202225"\n}\n' "${host}" "${host}" > "$conf/settings.json"
      fi
      cd "$root/app-${version}"
      exec wine ./Discord.exe --no-sandbox --disable-features=RendererCodeIntegrity --disable-gpu-sandbox "$@"
    '';
  };

  desktop = makeDesktopItem {
    name = "satucord";
    desktopName = "Satucord";
    comment = "Satucord desktop app";
    exec = "satucord";
    icon = "satucord";
    categories = [ "Network" "InstantMessaging" ];
    startupWMClass = "discord.exe";
  };
in
symlinkJoin {
  name = "satucord-${version}";
  paths = [ launcher desktop ];
  postBuild = ''
    install -Dm644 ${icon} $out/share/icons/hicolor/256x256/apps/satucord.png
  '';
  meta = {
    description = "Satucord desktop client (2021 desktop app through wine)";
    platforms = [ "x86_64-linux" ];
    mainProgram = "satucord";
  };
}
