// Satucord: own look for the login/register pages, in the style of system24 (refact0r's TUI theme):
// DM Mono, square corners, 2px panel border with the label set into it, neutral greys, purple accent.
// No background artwork, no QR login, reworded copy. Scoped to .characterBackground-2itjYF (auth pages only).
(function () {
  var R = '.characterBackground-2itjYF', B = R + ' .authBox-hW6HRx';
  var css = document.createElement('style');
  css.textContent = [
    "@font-face{font-family:'Satu DM Mono';font-weight:300;font-display:swap;src:url(/assets/satu-dmmono-300.woff2) format('woff2')}",
    "@font-face{font-family:'Satu DM Mono';font-weight:400;font-display:swap;src:url(/assets/satu-dmmono-400.woff2) format('woff2')}",
    "@font-face{font-family:'Satu DM Mono';font-weight:500;font-display:swap;src:url(/assets/satu-dmmono-500.woff2) format('woff2')}",
    R + '{background:#121212!important}',
    R + ' .artwork-1adZW0,' + R + ' .logo-2iEHEq,' + R + ' .qrLogin-1AOZMt,' + R + ' .verticalSeparator-3huAjp,' +
      R + ' .subText-1XkjIB{display:none!important}',
    B + "{position:relative;overflow:visible!important;background:#1a1a1a!important;border:2px solid #3d3d3d!important;" +
      "border-radius:0!important;box-shadow:none!important;width:460px!important;max-width:calc(100vw - 32px);" +
      "padding:30px 32px 26px!important;box-sizing:border-box;transition:border-color .2s ease;" +
      "font-family:'Satu DM Mono',ui-monospace,Consolas,monospace!important;font-weight:300;letter-spacing:-.05ch}",
    B + ':hover,' + B + ':focus-within{border-color:#5a5a5a!important}',
    B + '::before{content:attr(data-label);position:absolute;top:-.75em;left:14px;width:auto!important;height:auto!important;right:auto!important;padding:0 6px;background:#121212;' +
      'color:#8a8a8a;font-size:13px;font-weight:500;line-height:1.4}',
    B + ' *{font-family:inherit!important;border-radius:0!important;letter-spacing:inherit}',
    R + ' .authBoxExpanded-2jqaBe{width:460px!important}',
    R + ' .mainLoginContainer-1ddwnR{width:100%!important}',
    R + ' .centeringWrapper-2Rs1dR{text-align:left!important}',
    R + ' .title-jXR8lp{text-align:left!important;font-size:20px!important;font-weight:500!important;color:#ededed!important}',
    R + ' .colorHeaderSecondary-3Sp3Ft{text-align:left!important;color:#9a9a9a!important;font-size:13px!important;line-height:19px}',
    R + ' h5{text-transform:lowercase!important;font-size:13px!important;font-weight:400!important;color:#9a9a9a!important}',
    R + ' input.inputDefault-_djjkz{background:#121212!important;border:1px solid #3d3d3d!important;height:40px!important;' +
      'color:#ededed!important;padding:0 10px!important;font-weight:400!important;transition:border-color .2s ease}',
    R + ' input.inputDefault-_djjkz:focus{border-color:#8b5cf6!important}',
    // browser autofill: keep fields dark instead of light blue
    R + ' input:-webkit-autofill,' + R + ' input:-webkit-autofill:hover,' + R + ' input:-webkit-autofill:focus{' +
      '-webkit-box-shadow:0 0 0 60px #121212 inset!important;-webkit-text-fill-color:#ededed!important;caret-color:#ededed}',
    // birthday dropdowns (react-select): same size/borders as the inputs
    R + ' .inputs-14Hc7m{gap:8px}',
    R + ' .inputs-14Hc7m [class*="-control"]{background:#121212!important;border:1px solid #3d3d3d!important;min-height:40px!important;box-shadow:none!important}',
    R + ' .inputs-14Hc7m [class*="-control"]:hover{border-color:#5a5a5a!important}',
    R + ' .inputs-14Hc7m [class*="-menu"]{background:#1a1a1a!important;border:1px solid #3d3d3d!important;box-shadow:none!important}',
    R + ' .inputs-14Hc7m [class*="-option"]{background:transparent!important;color:#c8c8c8!important}',
    R + ' .inputs-14Hc7m [class*="-option"]:hover{background:#262626!important}',
    R + ' .inputs-14Hc7m *{font-size:13px!important;color:#c8c8c8}',
    R + ' .inputs-14Hc7m [class*="-placeholder"]{color:#666!important}',
    R + ' input,' + R + ' button{outline:none!important}',
    R + ' .colorBrand-3pXr91{background:#8b5cf6!important;color:#121212!important;font-weight:500!important;transition:background .2s ease}',
    R + ' .colorBrand-3pXr91:hover{background:#a78bfa!important}',
    R + ' .colorBrand-3pXr91:active{background:#7c3aed!important}',
    R + ' .colorLink-35jkBc,' + R + ' a{color:#a78bfa!important}',
    R + ' .satu-brand{display:flex;align-items:baseline;gap:10px;margin:0 0 20px;color:#ededed;font-size:15px;font-weight:500}',
    R + ' .satu-brand span{color:#666;font-weight:300;font-size:13px}',
  ].join('\n');
  (document.head || document.documentElement).appendChild(css);

  // exact on-screen text -> our wording (only inside the auth box)
  var TEXT = {
    'Welcome back!': 'log in to satucord',
    "We're so excited to see you again!": 'Use your Satucord account. Discord accounts don\'t work here.',
    'Email or Phone Number': 'email',
    'Forgot your password?': 'forgot password?',
    'Log In': 'log in',
    'Login': 'log in',
    'Need an account?': 'new here?',
    'Register': 'make an account',
    'Create an account': 'join satucord',
    'Continue': 'create account',
    'Already have an account?': 'have an account? log in',
    'Date of birth': 'birthday',
  };

  // autofill hints: stops Chrome putting the email into the invite key field
  var HINTS = { satu_invite_key: 'off', invite_key: 'off', email: 'email', username: 'username', password: '' };
  function hints(box) {
    var reg = /^\/register/.test(location.pathname);
    box.querySelectorAll('input').forEach(function (i) {
      var n = i.getAttribute('name') || '';
      var v = n === 'password' ? (reg ? 'new-password' : 'current-password') :
              (/key/i.test(n) ? 'off' : (HINTS[n] !== undefined ? HINTS[n] : null));
      if (v !== null && i.getAttribute('autocomplete') !== v) i.setAttribute('autocomplete', v);
      if (/key/i.test(n)) { i.setAttribute('autocapitalize', 'characters'); i.setAttribute('spellcheck', 'false'); i.setAttribute('data-lpignore', 'true'); }
    });
  }

  function apply() {
    var box = document.querySelector(B);
    if (!box) return;
    hints(box);
    box.setAttribute('data-label', /^\/register/.test(location.pathname) ? 'register' : 'login');
    if (!box.querySelector('.satu-brand')) {
      var b = document.createElement('div');
      b.className = 'satu-brand';
      b.innerHTML = 'satucord<span>// 2021 revival server</span>';
      var wrap = box.querySelector('.centeringWrapper-2Rs1dR') || box;
      wrap.insertBefore(b, wrap.firstChild);
    }
    var w = document.createTreeWalker(box, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) {
      var t = n.nodeValue.trim();
      if (TEXT.hasOwnProperty(t)) n.nodeValue = n.nodeValue.replace(t, TEXT[t]);
    }
  }

  var pending = false;
  new MutationObserver(function () {
    if (!pending) { pending = true; requestAnimationFrame(function () { pending = false; apply(); }); }
  }).observe(document.documentElement, { childList: true, subtree: true, characterData: true });
})();
