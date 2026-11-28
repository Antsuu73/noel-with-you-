const musicBtn = document.getElementById("music");
const bgMusic = document.getElementById("bgMusic");

musicBtn.addEventListener("click", () => {
    if (bgMusic.paused) {
        bgMusic.play();
        musicBtn.setAttribute("aria-pressed", "true");
        musicBtn.querySelector("span").textContent = "Tắt nhạc";
    } else {
        bgMusic.pause();
        musicBtn.setAttribute("aria-pressed", "false");
        musicBtn.querySelector("span").textContent = "Bật nhạc";
    }
});


