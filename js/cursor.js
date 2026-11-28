(function (N) {
  N.initCursor = function (glow) {
    if (!window.matchMedia("(pointer: fine)").matches) return;
    var x = window.innerWidth * 0.5;
    var y = window.innerHeight * 0.4;
    var cx = x;
    var cy = y;
    var last = 0;
    var alive = 0;

    window.addEventListener("pointermove", function (e) {
      x = e.clientX;
      y = e.clientY;
      if (N.reduced || N.paused) return;
      var now = performance.now();
      if (now - last < 90 || alive > 18) return;
      last = now;
      alive += 1;
      var dot = document.createElement("i");
      dot.className = "cursor-snow";
      dot.style.left = e.clientX + "px";
      dot.style.top = e.clientY + "px";
      document.body.appendChild(dot);
      setTimeout(function () {
        dot.remove();
        alive -= 1;
      }, 1000);
    });

    function loop() {
      cx += (x - cx) * 0.12;
      cy += (y - cy) * 0.12;
      glow.style.left = cx + "px";
      glow.style.top = cy + "px";
      requestAnimationFrame(loop);
    }
    requestAnimationFrame(loop);
  };
})(window.Noel = window.Noel || {});
