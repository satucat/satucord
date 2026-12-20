/* satu: invite keys on the 2021 client.
   - /register gets an "Invite key" field (/register?key=XXXX fills it); sent as invite_key.
   - /invite/CODE when logged out: the 2021 username-only "quick join" can't carry a key,
     so its button goes to /register instead and the invite is remembered.
   - after a successful signup or login, a remembered invite is opened again to accept it. */
(function () {
  // the 2021 client deletes window.sessionStorage once it boots, so keep our own handle
  var store = (function () { try { return window.sessionStorage; } catch (e) { return null; } })() ||
    { getItem: function () { return null; }, setItem: function () {}, removeItem: function () {} };

  var m = /[?&]key=([A-Za-z0-9-]+)/.exec(location.search);
  if (m) store.setItem('satuInviteKey', m[1].toUpperCase());

  var FIELD = 'satu_invite_key', label = null, labelText = '';

  function blockOf(el, common) { while (el && el.parentElement !== common) el = el.parentElement; return el; }

  function injectKeyField() {
    if (document.querySelector('input[name="' + FIELD + '"]')) return;
    var u = document.querySelector('input[name="username"]'), e = document.querySelector('input[name="email"]');
    if (!u || !e) return;
    var c = u.parentElement; while (c && !c.contains(e)) c = c.parentElement;
    if (!c) return;
    var ub = blockOf(u, c), eb = blockOf(e, c);
    var clone = ub.cloneNode(true);
    clone.querySelectorAll('[id]').forEach(function (n) { n.removeAttribute('id'); });
    clone.querySelectorAll('[for]').forEach(function (n) { n.removeAttribute('for'); });
    var inp = clone.querySelector('input');
    inp.name = FIELD; inp.type = 'text'; inp.value = store.getItem('satuInviteKey') || '';
    inp.setAttribute('autocomplete', 'off'); inp.setAttribute('spellcheck', 'false');
    inp.removeAttribute('aria-describedby');
    inp.addEventListener('input', function () { store.setItem('satuInviteKey', inp.value.trim().toUpperCase()); setError(''); });
    var walker = document.createTreeWalker(clone, NodeFilter.SHOW_TEXT), t;
    while ((t = walker.nextNode())) { if (t.nodeValue.trim()) { label = t.parentElement; break; } }
    if (label) { label.textContent = 'Invite key'; labelText = label.textContent; }
    c.insertBefore(clone, eb);
  }

  function fixQuickJoin(code) {
    var u = document.querySelector('input[name="username"]');
    if (!u || document.querySelector('input[name="password"]')) return;
    var btn = document.querySelector('button[type="submit"]');
    if (!btn || btn.dataset.satu) return;
    store.setItem('satuPendingInvite', code);
    var b = u; while (b.parentElement && !b.parentElement.contains(btn)) b = b.parentElement;
    b.style.display = 'none';
    // the 'Username' label sits outside that block; hide it too
    var form = btn.closest('form') || document.body;
    form.querySelectorAll('h5, label').forEach(function (l) { if (/^username$/i.test(l.textContent.trim())) l.style.display = 'none'; });
    btn.dataset.satu = '1';
    var txt = btn.querySelector('div') || btn; txt.textContent = 'Create account';
    btn.addEventListener('click', function (ev) {
      ev.preventDefault(); ev.stopImmediatePropagation();
      location.href = '/register';
    }, true);
  }

  function tick() {
    var p = location.pathname, inv = /^\/invite\/([A-Za-z0-9-]+)/.exec(p);
    if (/^\/register/.test(p)) injectKeyField();
    else if (inv) fixQuickJoin(inv[1]);
  }

  function setError(msg) {
    if (!label) return;
    label.textContent = msg ? labelText + ' - ' + msg : labelText;
    label.style.color = msg ? '#ed4245' : '';
  }

  function backToInvite() {
    var code = store.getItem('satuPendingInvite');
    if (!code) return;
    store.removeItem('satuPendingInvite');
    setTimeout(function () { location.href = '/invite/' + code; }, 400);
  }

  new MutationObserver(tick).observe(document.documentElement, { childList: true, subtree: true });

  var open = XMLHttpRequest.prototype.open, send = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function (method, url) { this.__satuUrl = url; return open.apply(this, arguments); };
  XMLHttpRequest.prototype.send = function (body) {
    var url = this.__satuUrl || '';
    if (/\/auth\/register$/.test(url) && typeof body === 'string') {
      try {
        var j = JSON.parse(body), f = document.querySelector('input[name="' + FIELD + '"]');
        j.invite_key = ((f && f.value) || store.getItem('satuInviteKey') || '').trim().toUpperCase();
        body = JSON.stringify(j);
      } catch (e) {}
      this.addEventListener('load', function () {
        var r = null; try { r = JSON.parse(this.responseText); } catch (e) {}
        setError(r && r.satu_key_error ? r.satu_key_error : '');
        if (this.status === 200) { store.removeItem('satuInviteKey'); backToInvite(); }
      });
    } else if (/\/auth\/login$/.test(url)) {
      this.addEventListener('load', function () { if (this.status === 200) backToInvite(); });
    }
    return send.call(this, body);
  };
})();
