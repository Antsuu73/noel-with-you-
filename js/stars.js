(function (N) {
  N.initStars = function (canvas) {
    var ctx = canvas.getContext("2d");
    var w = 0;
    var h = 0;
    var stars = [];
    var shoot = null;

    function resize() {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = canvas.clientWidth;
      h = canvas.clientHeight;
      canvas.width = Math.max(1, w * dpr);
      canvas.height = Math.max(1, h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var count = Math.max(80, Math.min(220, Math.round((w * h) / 11000)));
      stars = [];
      for (var i = 0; i < count; i++) {
        stars.push({
          x: Math.random() * w,
          y: Math.random() * h * 0.76,
          r: Math.random() < 0.08 ? 1.7 + Math.random() * 1.1 : 0.4 + Math.random() * 1.05,
          p: Math.random() * Math.PI * 2,
          s: 0.6 + Math.random() * 2.2,
          warm: Math.random() < 0.18
        });
      }
    }

    function frame(t) {
      if (!N.paused && w) {
        ctx.clearRect(0, 0, w, h);
        for (var i = 0; i < stars.length; i++) {
          var st = stars[i];
          var wave = N.reduced ? 0.8 : 0.25 + (Math.sin(t * 0.001 * st.s + st.p) * 0.5 + 0.5) * 0.75;
          ctx.globalAlpha = wave;
          ctx.fillStyle = st.warm ? "#ffe1b0" : "#ffffff";
          ctx.beginPath();
          ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2);
          ctx.fill();
          if (st.r > 1.7) {
            ctx.globalAlpha = wave * 0.28;
            ctx.beginPath();
            ctx.arc(st.x, st.y, st.r * 4.2, 0, Math.PI * 2);
            ctx.fill();
          }
        }
        ctx.globalAlpha = 1;
        if (!N.reduced) {
          if (!shoot && Math.random() < 0.012) {
            shoot = {
              x: Math.random() * w * 0.65,
              y: Math.random() * h * 0.32 + 8,
              vx: 7 + Math.random() * 4,
              vy: 2.2 + Math.random() * 2,
              life: 42
            };
          }
          if (shoot) {
            shoot.x += shoot.vx;
            shoot.y += shoot.vy;
            shoot.life -= 1;
            var g = ctx.createLinearGradient(shoot.x, shoot.y, shoot.x - shoot.vx * 7, shoot.y - shoot.vy * 7);
            g.addColorStop(0, "rgba(255,255,255,0.95)");
            g.addColorStop(1, "rgba(255,255,255,0)");
            ctx.strokeStyle = g;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(shoot.x, shoot.y);
            ctx.lineTo(shoot.x - shoot.vx * 7, shoot.y - shoot.vy * 7);
            ctx.stroke();
            if (shoot.life <= 0 || shoot.x > w + 40) shoot = null;
          }
        }
      }
      if (!N.reduced) requestAnimationFrame(frame);
    }

    resize();
    window.addEventListener("resize", resize);
    requestAnimationFrame(frame);
  };
})(window.Noel = window.Noel || {});
