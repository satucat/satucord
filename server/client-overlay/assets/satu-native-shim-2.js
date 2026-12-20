/* satu: make the 2026 desktop app's DiscordNative look like the 2021 one */
(function () {
  var n = window.DiscordNative;
  if (!n) return;
  var noop = function () {};
  // deep no-op: any property is another no-op, calling it returns undefined
  var deep = new Proxy(noop, { get: function (t, k) { return k === 'then' ? undefined : deep; }, apply: function () { return undefined; } });
  var app = n.app || {};
  var remoteApp = Object.assign({}, app, {
    getVersion: function () { try { return app.getVersion(); } catch (e) { return '1.0.9003'; } },
    getReleaseChannel: function () { try { return app.getReleaseChannel(); } catch (e) { return 'ptb'; } },
    getModuleVersions: function () { try { return app.getModuleVersions(); } catch (e) { return {}; } },
    getBuildNumber: function () { try { return app.getBuildNumber(); } catch (e) { return 0; } },
    getPath: app.getPath || function () { return Promise.resolve(''); }
  });
  var extra = { remoteApp: remoteApp, remotePowerMonitor: n.powerMonitor || deep, __satuShim: true };
  var wrapped = new Proxy(Object.assign({}, n, extra), {
    get: function (t, k) { return k in t ? t[k] : (typeof k === 'string' ? deep : undefined); }
  });
  // window.DiscordNative is locked by the 2026 app, so the 2021 bundles are patched to read this instead
  window.__satuNative = wrapped;
  console.log('[satu shim] DiscordNative wrapped, keys:', Object.keys(n).join(','));
})();
