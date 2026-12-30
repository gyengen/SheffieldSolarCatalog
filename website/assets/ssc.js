(() => {
  const panel = document.querySelector(".observation");
  if (!panel) return;
  const tabs = [...panel.querySelectorAll("button[role='tab'][data-layer]")];
  if (!tabs.length) return;
  function activate(button, focus = false) {
    for (const choice of tabs) {
      const active = choice === button;
      choice.setAttribute("aria-selected", String(active));
      choice.setAttribute("tabindex", active ? "0" : "-1");
      const target = document.getElementById(choice.dataset.layer);
      if (target) target.hidden = !active;
    }
    if (focus) button.focus();
  }
  for (const button of tabs) {
    button.addEventListener("click", () => activate(button));
    button.addEventListener("keydown", (event) => {
      const idx = tabs.indexOf(button);
      let next = -1;
      if (event.key === "ArrowRight") next = (idx + 1) % tabs.length;
      else if (event.key === "ArrowLeft") next = (idx - 1 + tabs.length) % tabs.length;
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = tabs.length - 1;
      if (next >= 0) {
        event.preventDefault();
        activate(tabs[next], true);
      }
    });
  }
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
