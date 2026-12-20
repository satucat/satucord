// Satucord: Saturn#0001's name cycles smoothly through the rainbow everywhere it shows
// (messages, member list, DMs, popouts), whatever their role colour is.
// One flat colour at a time, every copy in sync. Matched by user id via React props,
// so nicknames and other people called "Saturn" don't matter.
(function () {
  var IDS = { '1583946609803137066': 1 };   // Saturn#0001
  var PERIOD = 6000;                         // ms per full loop

  var css = document.createElement('style');
  css.textContent =
    '@property --satu-h{syntax:"<number>";inherits:true;initial-value:0}' +
    '@keyframes satuRb{from{--satu-h:0}to{--satu-h:360}}' +
    '.satu-rb{animation:satuRb ' + PERIOD + 'ms linear infinite;color:hsl(var(--satu-h),85%,68%)!important}' +
    '.satu-rb *{color:inherit!important}';
  (document.head || document.documentElement).appendChild(css);

  var SEL = '[class*="username-"],[class*="roleColor-"],[class*="nameAndDecorators-"],' +
            '[class*="nickname-"],[class*="headerText-"] [class*="name-"]';

  function fiberOf(el) {
    for (var k in el) if (k.indexOf('__reactInternalInstance$') === 0 || k.indexOf('__reactFiber$') === 0) return el[k];
    return null;
  }

  function userIdOf(el) {
    var f = fiberOf(el);
    for (var i = 0; f && i < 30; i++, f = f.return) {
      var p = f.memoizedProps;
      if (!p || typeof p !== 'object') continue;
      var id = (p.user && p.user.id) || (p.author && p.author.id) || p.userId ||
               (p.message && p.message.author && p.message.author.id);
      if (id) return String(id);
    }
    return null;
  }

  function mark(el) {
    // re-checked every scan: React reuses nodes in the virtualised lists
    var id = userIdOf(el), on = !!(id && IDS[id]), has = el.classList.contains('satu-rb');
    if (on && !has) {
      el.style.animationDelay = (-(Date.now() % PERIOD)) + 'ms';   // same phase as every other copy
      el.classList.add('satu-rb');
    } else if (!on && has) {
      el.classList.remove('satu-rb');
      el.style.animationDelay = '';
    }
  }

  var pending = false;
  function scan() {
    pending = false;
    var els = document.querySelectorAll(SEL);
    for (var i = 0; i < els.length; i++) mark(els[i]);
  }
  new MutationObserver(function () {
    if (!pending) { pending = true; requestAnimationFrame(scan); }
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
