 (function (N) {
  N.initParallax = function () {
    if (N.reduced || !window.matchMedia("(pointer: fine)").matches) return;
    var parts = [
      [".moon", 22, 12],
      [".aurora.a1", 30, 6],
      [".cloud-wrap", 16, 4],
      [".hill.far", -14, 0],
      [".hill.mid", -26, 0],
      [".village", -34, 0],
      [".forest", -40, 0],
      [".tree-anchor", -12, 0]
    ];
    var nodes = [];
    parts.forEach(function (part) {
      var el = document.querySelector(part[0]);
      if (el) nodes.push({ el: el, x: part[1], y: part[2] });
    });
    var tx = 0;
    var ty = 0;
    var cx = 0;
    var cy = 0;
    window.addEventListener("pointermove", function (e) {
      tx = e.clientX / window.innerWidth - 0.5;
      ty = e.clientY / window.innerHeight - 0.5;
    });
    function loop() {
      if (!N.paused) {
        cx += (tx - cx) * 0.045;
        cy += (ty - cy) * 0.045;
        nodes.forEach(function (node) {
          node.el.style.translate = (cx * node.x) + "px " + (cy * node.y) + "px";
        });
      }
      requestAnimationFrame(loop);
    }
    requestAnimationFrame(loop);
  };
})(window.Noel = window.Noel || {});
