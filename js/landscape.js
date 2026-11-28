(function (N) {
  N.initLandscape = function (forest, sparkles, town) {
    var i;
    for (i = 0; i < 20; i++) {
      var pine = document.createElement("div");
      var height = 80 + Math.random() * 120;
      pine.className = "pine" + (i % 2 ? " deep" : "");
      pine.style.setProperty("--h", height + "px");
      pine.style.left = (i + 0.35 + Math.random() * 0.4) * (100 / 20) + "%";
      pine.style.animationDelay = (-Math.random() * 5) + "s";
      pine.style.animationDuration = (5.2 + Math.random() * 3) + "s";
      forest.appendChild(pine);
    }

    for (i = 0; i < 42; i++) {
      var light = document.createElement("i");
      light.style.left = Math.random() * 100 + "%";
      light.style.bottom = (16 + Math.random() * 18) + "%";
      light.style.animationDelay = (Math.random() * 3) + "s";
      light.style.animationDuration = (1.8 + Math.random() * 2.4) + "s";
      if (Math.random() < 0.22) {
        light.style.background = "#ff8f8f";
        light.style.boxShadow = "0 0 6px #ff6b6b";
      }
      town.appendChild(light);
    }

    for (i = 0; i < 48; i++) {
      var spark = document.createElement("i");
      spark.style.left = Math.random() * 100 + "%";
      spark.style.bottom = Math.random() * 14 + "%";
      spark.style.animationDelay = (Math.random() * 3) + "s";
      spark.style.animationDuration = (1.6 + Math.random() * 2.4) + "s";
      sparkles.appendChild(spark);
    }
  };
})(window.Noel = window.Noel || {});
