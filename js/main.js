(function (N) {
  N.reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  N.paused = false;
  document.addEventListener("visibilitychange", function () {
    N.paused = document.hidden;
  });

  N.initStars(document.getElementById("stars"));
  N.initSnow(document.getElementById("snow"), document.getElementById("snow-front"));
  N.initLandscape(
    document.getElementById("forest"),
    document.getElementById("sparkles"),
    document.getElementById("town-lights")
  );
  N.initTree(document.getElementById("tree"));
  N.initGifts(document.getElementById("gifts"), document.getElementById("wish"));
  N.initMusic(document.getElementById("music"));
  N.initCursor(document.getElementById("cursor"));
  N.initParallax();
})(window.Noel = window.Noel || {});
