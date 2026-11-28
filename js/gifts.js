(function (N) {
  var WISHES = [
    "Chúc bạn một mùa Noel ấm áp.",
    "An lành, hạnh phúc và thật nhiều tiếng cười.",
    "Tuyết đã rơi — năm mới sẽ dịu dàng.",
    "Merry Christmas. Giữ lấy điều ấm áp.",
    "Một điều ước nhỏ cho đêm nay.",
    "Bình an cho bạn và những người thân."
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
