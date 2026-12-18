(() => {
  const form = document.querySelector("form[data-question-reply]");
  if (!form) return;

  const statusEl = form.querySelector(".q-status");
  const noteBox = form.querySelector("textarea[name=text]");
  const items = Array.from(form.querySelectorAll(".q-reply-item"));

  const clearStatus = () => {
    if (statusEl) {
      statusEl.hidden = true;
      statusEl.textContent = "";
    }
  };

  items.forEach((item) => {
    const buttons = Array.from(item.querySelectorAll(".q-choice"));
    const otherBtn = item.querySelector("[data-q-other]");
    const otherWrap = item.querySelector(".q-other-wrap");
    const otherInput = item.querySelector(".q-other-input");

    if (otherInput) {
      otherInput.addEventListener("input", clearStatus);
      otherInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") e.preventDefault();
      });
    }

    if (!buttons.length) return;

    const setOtherVisible = (show) => {
      if (otherWrap) otherWrap.hidden = !show;
      if (show && otherInput) otherInput.focus();
    };

    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const wasPressed = btn.getAttribute("aria-pressed") === "true";
        buttons.forEach((b) => b.setAttribute("aria-pressed", "false"));
        btn.setAttribute("aria-pressed", wasPressed ? "false" : "true");
        const isOther = otherBtn && otherBtn.getAttribute("aria-pressed") === "true";
        setOtherVisible(Boolean(isOther));
        clearStatus();
      });
    });
  });

  if (noteBox) noteBox.addEventListener("input", clearStatus);

  form.addEventListener(
    "submit",
    (e) => {
      const lines = [];
      items.forEach((item) => {
        const idx = item.getAttribute("data-q-index") || "";
        const active = item.querySelector('.q-choice[aria-pressed="true"]');
        const otherInput = item.querySelector(".q-other-input");
        let answer = "";
        if (active) {
          if (active.hasAttribute("data-q-other")) {
            answer = otherInput ? otherInput.value.trim() : "";
          } else {
            answer = active.getAttribute("data-q-choice") || active.textContent.trim();
          }
        } else if (otherInput && otherInput.hasAttribute("data-q-open")) {
          answer = otherInput.value.trim();
        }
        if (answer) {
          lines.push(`${idx}. ${answer}`);
        }
      });

      const extra = noteBox ? noteBox.value.trim() : "";
      if (extra) lines.push(extra);

      if (!lines.length) {
        e.preventDefault();
        e.stopImmediatePropagation();
        if (statusEl) {
          statusEl.textContent = "Pick at least one answer or write a note first.";
          statusEl.hidden = false;
        }
        return;
      }

      if (noteBox) noteBox.value = lines.join("\n");
    },
    true
  );
})();
