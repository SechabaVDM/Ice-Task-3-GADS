(function () {
  "use strict";

  if (!window.WORLD || !window.NoirGame) {
    const err = document.getElementById("load-error");
    if (err) err.style.display = "block";
    console.error("Game scripts failed to load. Use START-GAME.bat or run: python -m http.server 8080");
    return;
  }

  const canvas = document.getElementById("game");
  const statusEl = document.getElementById("status");
  const introText = document.getElementById("intro-text");
  const startBtn = document.getElementById("start-btn");
  const questionField = document.getElementById("question-field");
  const askBtn = document.getElementById("ask-btn");
  const overlay = document.getElementById("overlay");

  const game = new window.NoirGame(canvas, statusEl);

  let introChar = 0;
  let introTimer = 0;
  const introFull = window.WORLD.intro;

  function introLoop() {
    if (game.state !== "intro") return;
    introTimer += 0.016;
    while (introTimer >= 0.03 && introChar < introFull.length) {
      introTimer -= 0.03;
      introChar++;
    }
    introText.textContent = introFull.slice(0, introChar);
    requestAnimationFrame(introLoop);
  }
  requestAnimationFrame(introLoop);

  function beginGame() {
    introChar = introFull.length;
    introText.textContent = introFull;
    overlay.classList.add("hidden");
    game.start();
    canvas.focus();
  }

  startBtn.addEventListener("click", beginGame);

  document.addEventListener("keydown", (e) => {
    if (game.state !== "intro") return;
    if (e.code === "Enter" || e.code === "Space") {
      beginGame();
      e.preventDefault();
    }
  });

  askBtn.addEventListener("click", () => {
    game.askFromInput(questionField.value);
    questionField.value = "";
  });

  questionField.addEventListener("keydown", (e) => {
    if (e.code === "Enter") {
      game.askFromInput(questionField.value);
      questionField.value = "";
      e.preventDefault();
    }
    if (e.code === "Escape") {
      document.getElementById("custom-input").classList.remove("show");
      game.customInputMode = false;
    }
  });

  canvas.setAttribute("tabindex", "0");
  game.loop(performance.now());
})();
