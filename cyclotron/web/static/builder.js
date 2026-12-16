// Workout builder: in each step section (Duration, Primary Target, Secondary Target) shows only the
// fields the chosen type uses, and keeps today's watts or bpm beside each % field as it is typed. The page works
// without this script: every field is then shown, and the server reads only the ones that apply.
(function () {
  "use strict";
  const layout = document.querySelector(".builder-layout");
  const figures = layout ? { ftp: Number(layout.dataset.ftp) || 0, maxhr: Number(layout.dataset.maxhr) || 0 } : {};

  function sync(section) {
    const chooser = section.querySelector("[data-role]");
    if (!chooser) return;
    section.querySelectorAll("[data-show]").forEach((field) => { field.hidden = field.dataset.show !== chooser.value; });
  }

  function beside(input) {
    const out = input.parentElement.querySelector(".figure-beside");
    const figure = figures[input.dataset.of];
    const pct = /^\d+$/.test(input.value.trim()) ? Number(input.value.trim()) : 0;
    if (out) out.textContent = figure && pct ? `${Math.floor((figure * pct * 2 + 100) / 200)} ${input.dataset.of === "ftp" ? "W" : "bpm"}` : "";
  }

  document.querySelectorAll(".step-section").forEach((section) => {
    sync(section);
    section.addEventListener("change", (event) => { if (event.target.matches("[data-role]")) sync(section); });
  });
  document.querySelectorAll("input[data-of]").forEach((input) => {
    input.addEventListener("input", () => beside(input));
  });
})();
