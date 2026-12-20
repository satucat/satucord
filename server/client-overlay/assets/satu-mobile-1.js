/* satu: on phones the 2021 client hands every invite/login to the Discord mobile app via
   Discord's Firebase link service (discordapp.page.link), which refuses our addresses.
   Make phones look like a desktop browser so they get the normal web app instead,
   and lay the page out at desktop width (pinch to zoom). Runs before the client. */
(function () {
  var ua = navigator.userAgent;
  if (!/Android|iPhone|iPad|iPod|Mobile/i.test(ua)) return;
  var desktop = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36';
  try {
    Object.defineProperty(navigator, 'userAgent', { get: function () { return desktop; }, configurable: true });
    Object.defineProperty(navigator, 'platform', { get: function () { return 'Win32'; }, configurable: true });
    Object.defineProperty(navigator, 'maxTouchPoints', { get: function () { return 0; }, configurable: true });
  } catch (e) {}
  var vp = document.querySelector('meta[name="viewport"]');
  if (vp) vp.setAttribute('content', 'width=1100, user-scalable=yes');
})();
