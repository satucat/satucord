# Satucord

A self-hosted 2021-era chat client revival: a [Spacebar](https://github.com/spacebarchat/server)
backend serving the archived July 2021 web client, a real 2021 desktop app, and an Android
build via a fork of Aliucord Manager.

Not affiliated with Discord. This repo has no Discord code in it: the scripts fetch Discord's
own files from Discord's CDN at build/install time and patch them locally.

## Install (users)

| Platform | How |
|---|---|
| Web | https://satucord.satu.zip (or https://satucord.meowed.fyi) |
| Windows | Download and run [`SatucordSetup.exe`](https://satucord.satu.zip/install/SatucordSetup.exe). Per-user install, no admin, removable from Settings > Apps. |
| Linux | `curl -fsSL https://satucord.satu.zip/installer \| bash`. Native app in a WebKitGTK webview (no wine); the installer offers to install WebKitGTK + PyGObject. Remove with `... \| bash -s -- --uninstall`. The old wine route is still at `/installer-wine`. |
| NixOS / Nix | `nix run github:satucat/satucord`, or add `packages.x86_64-linux.satucord` from this flake. |
| Android | Install [`SatucordInstaller.apk`](https://satucord.satu.zip/install/SatucordInstaller.apk), open it, tap Install. |

Signing up needs an **invite key** from the server owner (`/register?key=XXXX`).

The desktop app installs as its own release channel (`satucord`), so it lives in
`%LOCALAPPDATA%\Satucord` + `%APPDATA%\discordsatucord` and never touches a normal Discord install.

## Layout

```
server/                 docker compose stack (Spacebar + nginx + helpers)
  docker-compose.yml
  nginx.conf            serves the client, proxies API/gateway/CDN, installers, update manifest
  fetch-client.py       downloads the 2021 web client by hash + applies the Satucord patches
  assets.txt            the 4536 asset filenames of web build 344f343 (2021-07-01)
  satucord.py           renames visible "Discord" -> "Satucord" in the UI strings
  client-overlay/       index.html + satu-*.js (register-with-key, mobile, rainbow name, ...)
  keys/                 invite-key gate for /auth/register + /keys manager page
  vidprobe/             ffprobe video sizes + JPEG posters (the 2021 client needs them)
  fake-email.sql        trigger: fake verified email + Nitro for new users
  updates/latest.json   pinned desktop update manifest (host 1.0.9002 + 2021 modules)
desktop/
  build/build-host.py   builds satucord-host-1.0.9002-win.tar.gz from Discord's signed host
  windows/              SatucordSetup.cs + build.cmd (compiles with the C# compiler in Windows)
  linux/satucord.py     Linux app: WebKitGTK webview (served at /install/satucord.py)
  linux/install.sh      Linux installer served at /installer (install-wine.sh: old wine route)
  satucord.ico/.png     purple app icon
nix/satucord.nix        Nix package of the webview app, exposed by flake.nix
android/                patch-aliucord.py + HostPatch.java: host-patched Aliucord injector/core for /aliucord/
```

Android lives in its own repo: a fork of [Aliucord Manager](https://github.com/Aliucord/Manager)
([satucat/Manager](https://github.com/satucat/Manager), branch `satucord`) that adds a step rewriting Discord's hardcoded hosts to the Satucord server,
and defaults to app name "Satucord", package `com.satucord`, purple icon.

## Self-hosting

```sh
cd server
cp db.env.example db.env; cp spacebar.env.example spacebar.env; cp .env.example .env   # set passwords + ADMIN_IDS
python3 fetch-client.py                     # ~140 MB from Discord's CDN, Wayback as fallback
# replace satucord.meowed.fyi with your host in nginx.conf and client-overlay/index.html
docker compose up -d
```

First start creates `data/config.json`. Set at least:

```jsonc
"api":     { "endpointPublic": "https://YOUR.HOST/api/v9" },
"gateway": { "endpointPublic": "wss://YOUR.HOST" },
"cdn":     { "endpointPublic": "https://YOUR.HOST", "endpointPrivate": "http://vidprobe:3013" },  // no trailing slashes
"register": { "requireInvite": false },
"integrations": { "gifs": { "klipy": { "enabled": true, "apiKey": "YOUR_KLIPY_KEY" } } }        // Tenor is gone
```

then `docker compose restart spacebar`. Put HTTPS in front of `127.0.0.1:3012` (Cloudflare
tunnel, Caddy, ...). Apply `fake-email.sql` with `psql` if you want the email/Nitro perks.

Desktop installers for your own host: build the package with `desktop/build/build-host.py`,
put it plus `SatucordSetup.exe`, `install.sh`, `satucord.py` and `satucord.png` in `server/client/install/`,
change `HostName` in `SatucordSetup.cs` (then `build.cmd <sha256>`) and `HOST` in `install.sh`.
Android: run `android/patch-aliucord.py --host YOUR.HOST`, copy `android/out/*` to `server/client/aliucord/`,
and set `SatucordHosts.HOST` in the Manager fork before building it.

## Notes

- Spacebar can't decode ETF, so the entry bundle is patched to always use the JSON gateway.
- Chrome/Safe Browsing may flag the site because it looks like a login page for a big brand.
  The desktop and Android apps aren't affected.
