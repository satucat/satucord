// Satucord: bring back bouncy webms. Videos whose frame size changes mid-file used to make the
// whole embed grow and shrink in chat, pushing the messages around. The client locks the player box
// to the size the server reports, so the bounce stayed trapped inside it. This resizes the box (and
// with it the message and the chat) to every new frame size. Normal videos never change size.
//
// Performance: frame-size changes can come every frame. Heights are written at most once per screen
// refresh, the box width is measured once, and nothing reads layout after writing, so the browser
// never has to re-lay out the chat synchronously and input stays responsive.
(function () {
  var dirty = [];

  function flush() {
    for (var i = 0; i < dirty.length; i++) {
      var v = dirty[i], st = v.__satu;
      v.__satuQueued = false;
      if (!v.videoWidth || !v.videoHeight || !st.w) continue;
      var h = Math.max(2, Math.round(st.w * v.videoHeight / v.videoWidth));
      if (h === st.h) continue;
      st.h = h;
      var px = h + 'px';
      st.wrap.style.height = px;
      v.style.height = px;
      if (st.outer) st.outer.style.height = px;
    }
    dirty.length = 0;
  }

  function hook(v) {
    if (v.__satu) return;
    var st = v.__satu = { first: null, w: 0, h: 0, wrap: null, outer: null };
    v.addEventListener('resize', function () {
      var size = v.videoWidth + 'x' + v.videoHeight;
      if (st.first === null) { st.first = size; return; }   // first frame: keep the normal box
      if (!st.wrap) {                                        // set up once, before any writes
        st.wrap = v.parentElement;
        var o = st.wrap && st.wrap.parentElement;
        st.outer = o && /imageWrapper|embedWrapper/.test(o.className) ? o : null;
        st.w = st.wrap ? st.wrap.clientWidth : 0;
        v.style.objectFit = 'fill';
      }
      if (!v.__satuQueued) {
        v.__satuQueued = true;
        if (dirty.push(v) === 1) requestAnimationFrame(flush);
      }
    });
  }

  var pending = false;
  new MutationObserver(function () {
    if (pending) return;
    pending = true;
    requestAnimationFrame(function () {
      pending = false;
      var vs = document.getElementsByTagName('video');
      for (var i = 0; i < vs.length; i++) hook(vs[i]);
    });
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
