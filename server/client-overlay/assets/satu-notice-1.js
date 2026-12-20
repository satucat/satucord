// Satucord: one-time "this is a revival" notice on the login/register pages.
// Shown once per browser/app (remembered in localStorage).
(function () {
  var KEY = 'satu-revival-notice-1';
  var LS = window.localStorage;   // keep our own handle: the 2021 client deletes window.localStorage after boot
  try { if (LS.getItem(KEY)) return; } catch (e) { return; }

  function show() {
    var wrap = document.createElement('div');
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.setAttribute('aria-labelledby', 'satu-notice-title');
    wrap.style.cssText = 'position:fixed;inset:0;z-index:100000;display:flex;align-items:center;justify-content:center;' +
      'background:rgba(0,0,0,.7);font-family:Whitney,"Helvetica Neue",Helvetica,Arial,sans-serif;padding:16px';
    wrap.innerHTML =
      '<div style="background:#36393f;color:#dcddde;border-radius:8px;max-width:440px;width:100%;padding:24px 24px 16px;box-sizing:border-box">' +
        '<h2 id="satu-notice-title" style="margin:0 0 12px;color:#fff;font-size:20px;font-weight:600;line-height:24px">Welcome to Satucord</h2>' +
        '<p style="margin:0 0 10px;font-size:15px;line-height:20px">Satucord is a <b style="color:#fff">revival</b> of the 2021 Discord app, ' +
          'self-hosted by satu for friends on the open-source Spacebar server.</p>' +
        '<p style="margin:0 0 10px;font-size:15px;line-height:20px">It is <b style="color:#fff">not Discord</b> and not affiliated with Discord Inc. ' +
          'Your Discord login won\'t work here, and you should never enter it here.</p>' +
        '<p style="margin:0 0 20px;font-size:15px;line-height:20px">To join, make a Satucord account with an invite key from satu.</p>' +
        '<div style="display:flex;justify-content:flex-end">' +
          '<button type="button" style="background:#7c3aed;color:#fff;border:0;border-radius:3px;padding:2px 16px;min-width:96px;' +
            'height:38px;font-size:14px;font-weight:500;cursor:pointer">Got it</button>' +
        '</div>' +
      '</div>';
    var btn = wrap.querySelector('button');
    btn.onmouseenter = function () { btn.style.background = '#6d28d9'; };
    btn.onmouseleave = function () { btn.style.background = '#7c3aed'; };
    function close() {
      try { LS.setItem(KEY, '1'); } catch (e) {}
      wrap.remove();
      document.removeEventListener('keydown', onKey, true);
    }
    function onKey(e) { if (e.key === 'Escape' || e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); close(); } }
    btn.onclick = close;
    document.addEventListener('keydown', onKey, true);
    document.body.appendChild(wrap);
    btn.focus();
  }

  // the client is a single-page app: watch for it landing on /login or /register
  var t = setInterval(function () {
    if (!document.body || !/^\/(login|register)/.test(location.pathname)) return;
    clearInterval(t);
    show();
  }, 400);
})();
