(() => {
  const panel = document.querySelector(".observation");
  if (!panel) return;
  const view = panel.querySelector(".image-view");
  const windowEl = view.querySelector(".movie-window");
  const video = view.querySelector("video");
  const play = view.querySelector(".play");
  const slider = view.querySelector("input");
  const stamp = view.querySelector("time");
  const count = view.querySelector(".movie-count");
  const last = Number(slider.max);
  const fps = 6;
  video.muted = true;
  let visible = false;
  let running = !matchMedia("(prefers-reduced-motion: reduce)").matches;
  video.autoplay = running;
  if (!running) video.pause();
  let animation;

  function display(index) {
    // Match noaa-13354-times.csv. The first 19 intervals are six hours each.
    const hours = Math.min(index, 19) * 6 + Math.max(0, index - 19);
    const date = new Date(Date.parse("2023-06-26T05:59:23Z") + hours * 3600000);
    const iso = date.toISOString();
    stamp.dateTime = iso;
    stamp.textContent = date.getUTCDate() + (date.getUTCMonth() === 5 ? " Jun" : " Jul")
      + " 2023 · " + iso.slice(11, 16) + " UTC";
    slider.value = index;
    slider.setAttribute("aria-valuetext", stamp.textContent);
    count.textContent = (index + 1) + " / " + (last + 1);
  }
  function tick() {
    const index = Math.min(last, Math.floor(video.currentTime * fps));
    if (index !== Number(slider.value)) display(index);
    if (!video.paused) animation = requestAnimationFrame(tick);
  }
  function onPlay() {
    play.textContent = "Pause";
    cancelAnimationFrame(animation);
    tick();
  }
  video.addEventListener("play", onPlay);
  if (!video.paused) onPlay();
  video.addEventListener("pause", () => {
    play.textContent = "Play";
    cancelAnimationFrame(animation);
  });
  function sync() {
    if (!visible || view.hidden || document.hidden || !running) {
      video.autoplay = false;
      video.pause();
      return;
    }
    // Keep the manual control available if the browser blocks autoplay.
    if (video.paused) video.play().catch(() => { play.textContent = "Play"; });
  }
  function seek(index) {
    running = false;
    sync();
    index = Math.max(0, Math.min(last, index));
    video.currentTime = (index + 0.5) / fps;
    display(index);
  }
  play.onclick = () => { running = video.paused; sync(); };
  slider.oninput = () => seek(Number(slider.value));
  view.querySelector(".previous").onclick = () => seek(Number(slider.value) - 1);
  view.querySelector(".next").onclick = () => seek(Number(slider.value) + 1);
  const layers = panel.querySelectorAll("button[data-layer]");
  for (const button of layers) {
    button.addEventListener("click", () => {
      for (const choice of layers) {
        choice.setAttribute("aria-pressed", String(choice === button));
        document.getElementById(choice.dataset.layer).hidden = choice !== button;
      }
      view.hidden = button.dataset.layer === "output";
      if (!view.hidden) {
        windowEl.dataset.view = button.dataset.layer;
        video.setAttribute("aria-label", button.textContent + " for NOAA 13354");
      }
      sync();
    });
  }
  display(0);
  document.addEventListener("visibilitychange", sync);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    sync();
  }).observe(windowEl);
})();

(() => {
  if (!document.querySelector(".arithmatex")) return;
  window.MathJax = {
    tex: {
      inlineMath: [["\\(", "\\)"]],
      displayMath: [["\\[", "\\]"]],
      processEscapes: true,
      processEnvironments: true,
    },
    options: {
      ignoreHtmlClass: ".*|",
      processHtmlClass: "arithmatex",
    },
  };
  const script = document.createElement("script");
  script.src = "https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js";
  script.async = true;
  document.head.appendChild(script);
})();
