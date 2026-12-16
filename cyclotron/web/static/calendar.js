// Calendar drag-and-drop (ported from v1 calendar.js): lets an unmatched session from today on, or a workout from
// the Add Workout panel, be dragged onto any day >= today. Pop-up dialogs are handled by static/popout.js.
(function () {
  "use strict";
  const grid = document.querySelector(".cal[data-csrf]");
  if (!grid) return;
  const csrf = grid.dataset.csrf;
  const back = grid.dataset.back;

  async function post(action, fields) {
    const body = new URLSearchParams({ csrf_token: csrf, back: back, ...fields });
    const reply = await fetch(action, { method: "POST", body: body, credentials: "same-origin" });
    window.location.href = reply.redirected ? reply.url : back;
  }

  let dragged = null;
  document.querySelectorAll("[data-session][draggable], [data-workout][draggable]").forEach((item) => {
    item.addEventListener("dragstart", (event) => {
      dragged = item;
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", item.dataset.session || item.dataset.workout);
    });
    item.addEventListener("dragend", () => { dragged = null; });
  });

  document.querySelectorAll(".cal-day[data-drop]").forEach((day) => {
    day.addEventListener("dragover", (event) => {
      if (!dragged) return;
      event.preventDefault();
      day.classList.add("cal-drop");
    });
    day.addEventListener("dragleave", () => day.classList.remove("cal-drop"));
    day.addEventListener("drop", (event) => {
      event.preventDefault();
      day.classList.remove("cal-drop");
      if (!dragged) return;
      const when = day.dataset.date;
      if (dragged.dataset.session) post(`/calendar/sessions/${dragged.dataset.session}/move`, { date: when });
      else post("/calendar/sessions", { workout: dragged.dataset.workout, date: when });
    });
  });

  // Close open per-day + menus when clicking outside or pressing Escape.
  document.addEventListener("click", (event) => {
    document.querySelectorAll("details.cal-add[open]").forEach((menu) => {
      if (!menu.contains(event.target)) menu.removeAttribute("open");
    });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    document.querySelectorAll("details.cal-add[open]").forEach((menu) => menu.removeAttribute("open"));
  });
})();
