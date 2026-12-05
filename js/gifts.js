(function (N) {
  var WISHES = [
    "Thương nhi nhìu lúm á",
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
        var willOpen = !gift.classList.contains("open");
        gifts.forEach(function (other) {
          if (other !== gift) other.classList.remove("open");
        });
        gift.classList.toggle("open", willOpen);
        live.textContent = willOpen ? gift.dataset.wish : "";
      });
    });

    document.addEventListener("click", function () {
      gifts.forEach(function (gift) {
        gift.classList.remove("open");
      });
      live.textContent = "";
    });
  };
})(window.Noel = window.Noel || {});
