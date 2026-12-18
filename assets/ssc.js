(() => {
  const panel = document.querySelector(".observation");
  if (!panel) return;
  const image = panel.querySelector("#region");
  const view = panel.querySelector(".image-view");
  const source = image.src;
  const layers = panel.querySelectorAll("button[data-layer]");
  for (const button of layers) {
    button.addEventListener("click", () => {
      for (const choice of layers) {
        choice.setAttribute("aria-pressed", String(choice === button));
        document.getElementById(choice.dataset.layer).hidden = choice !== button;
      }
      view.hidden = button.dataset.layer === "output";
      if (view.hidden) return;
      image.src = source.replace("masks.png", button.dataset.layer + ".png");
      image.alt = button.textContent + " for NOAA 13354";
    });
  }
})();
