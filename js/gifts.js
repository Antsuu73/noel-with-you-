(function (N) {
  var WISHES = [
    "Thương nhi nhìu lúm ><",
    "Giáng sinh dui dẻ nhoa",
    "You are my everything.",
    "I luv you forever",
    "Cảm ơn vì đã đến với tui nha <3",
    "Giữ gìn sức khỏe nha bệnh tui sót"
  ];

  N.initGifts = function (box, live) {
    var pool = [];
    var gifts = box.querySelectorAll(".gift");

    function nextWish() {
      if (!pool.length) pool = WISHES.slice();
      return pool.splice(Math.floor(Math.random() * pool.length), 1)[0];
    }

    gifts.forEach(function (gift) {
      gift.addEventListener("click", function (e) {
        e.stopPropagation();
        var msg = gift.querySelector(".msg");
        if (!gift.dataset.wish) {
          gift.dataset.wish = nextWish();
          msg.textContent = gift.dataset.wish;
        }
        var open = gift.classList.toggle("open");
        live.textContent = open ? gift.dataset.wish : "";
      });
    });
  };
})(window.Noel = window.Noel || {});
