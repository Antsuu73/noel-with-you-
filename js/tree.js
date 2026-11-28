(function (N) {
  var COLORS = ["#ff5d5d", "#ffd56a", "#7dffb3", "#8ecbff", "#fff4d2"];
  var LIGHTS = [
    [50, 16], [40, 26], [60, 26],
    [34, 36], [50, 34], [66, 36],
    [28, 48], [42, 50], [58, 50], [72, 48],
    [22, 62], [36, 64], [50, 58], [64, 64], [78, 62],
    [16, 76], [30, 78], [46, 74], [60, 78], [74, 76], [86, 72],
    [24, 88], [40, 90], [56, 86], [72, 90]
  ];
  var BALLS = [
    [46, 30, "#e53935"],
    [62, 40, "#f0d060"],
    [34, 52, "#3d7eff"],
    [70, 60, "#e53935"],
    [42, 66, "#f7f7f7"],
    [56, 74, "#2f9e6b"],
    [26, 78, "#f0d060"],
    [78, 80, "#3d7eff"],
    [48, 88, "#c62828"]
  ];

  N.initTree = function (root) {
    var lights = root.querySelector(".lights");
    var ornaments = root.querySelector(".ornaments");
    var i;

    for (i = 0; i < LIGHTS.length; i++) {
      var bulb = document.createElement("i");
      bulb.className = "bulb";
      bulb.style.left = LIGHTS[i][0] + "%";
      bulb.style.top = LIGHTS[i][1] + "%";
      bulb.style.setProperty("--bulb", COLORS[i % COLORS.length]);
      bulb.style.animationDelay = (-Math.random() * 1.6) + "s";
      bulb.style.animationDuration = (1 + Math.random() * 1.3) + "s";
      lights.appendChild(bulb);
    }

    for (i = 0; i < BALLS.length; i++) {
      var ball = document.createElement("span");
      ball.className = "bauble";
      ball.style.left = BALLS[i][0] + "%";
      ball.style.top = BALLS[i][1] + "%";
      ball.style.setProperty("--ball", BALLS[i][2]);
      ball.style.animationDelay = (-Math.random() * 2) + "s";
      ball.appendChild(document.createElement("i"));
      ornaments.appendChild(ball);
    }

    function burst() {
      root.classList.remove("burst");
      void root.offsetWidth;
      root.classList.add("burst");
      clearTimeout(root._burst);
      root._burst = setTimeout(function () { root.classList.remove("burst"); }, 1400);
    }

    root.addEventListener("click", burst);
    root.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        burst();
      }
    });
  };
})(window.Noel = window.Noel || {});
