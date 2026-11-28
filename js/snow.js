(function (N) {
  N.initSnow = function (canvas, front) {
    var ctx = canvas.getContext("2d");
    var w = 0;
    var h = 0;
    var flakes = [];

    function make(atBottom) {
      return {
        x: Math.random() * w,
        y: atBottom ? Math.random() * h : -10,
        r: 0.5 + Math.random() * 2.3,
        vy: 0.35 + Math.random() * 1.15,
        vx: -0.25 + Math.random() * 0.5,
        o: 0.22 + Math.random() * 0.6
      };
    }

    function resize() {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = canvas.clientWidth;
      h = canvas.clientHeight;
      canvas.width = Math.max(1, w * dpr);
      canvas.height = Math.max(1, h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var count = Math.max(100, Math.min(240, Math.round(w / 7)));
      flakes = [];
      for (var i = 0; i < count; i++) flakes.push(make(true));
    }

    function frame(t) {
      if (!N.paused && w) {
        var wind = Math.sin(t * 0.00018) * 0.55;
        ctx.clearRect(0, 0, w, h);
        ctx.fillStyle = "#ffffff";
        for (var i = 0; i < flakes.length; i++) {
          var p = flakes[i];
          p.x += p.vx + wind * p.r * 0.35;
          p.y += p.vy * (0.55 + p.r * 0.35);
          if (p.y > h + 6) {
            p.y = -8;
            p.x = Math.random() * w;
          }
          if (p.x > w + 8) p.x = -8;
          if (p.x < -8) p.x = w + 8;
          ctx.globalAlpha = p.o;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      }
      if (!N.reduced) requestAnimationFrame(frame);
    }

    for (var n = 0; n < 34; n++) {
      var flake = document.createElement("i");
      flake.className = "flake";
      var size = 2 + Math.random() * 6;
      flake.style.width = size + "px";
      flake.style.height = size + "px";
      flake.style.left = Math.random() * 100 + "%";
      flake.style.opacity = String(0.35 + Math.random() * 0.6);
      flake.style.setProperty("--dx", (Math.random() * 50 - 20) + "px");
      flake.style.animationDuration = (9 + Math.random() * 14) + "s";
      flake.style.animationDelay = (-Math.random() * 16) + "s";
      if (size > 5) flake.style.filter = "blur(1px)";
      front.appendChild(flake);
    }

    resize();
    window.addEventListener("resize", resize);
    if (N.reduced) {
      requestAnimationFrame(function () { frame(0); });
    } else {
      requestAnimationFrame(frame);
    }
  };
})(window.Noel = window.Noel || {});
