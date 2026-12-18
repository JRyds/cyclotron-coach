// Floating pop-out tooltip for month-by-week roadmap grids (Coach cards & Progress).
(function () {
  'use strict';
  document.querySelectorAll('[data-roadmap]').forEach((wrap, idx) => {
    const pop = wrap.querySelector('.rm-popout');
    if (!pop) return;
    if (!pop.id) pop.id = `rm-pop-${idx + 1}`;
    const titleEl = pop.querySelector('.rm-pop-title');
    const metaEl = pop.querySelector('.rm-pop-meta');
    const focusEl = pop.querySelector('.rm-pop-focus');
    const chipsEl = pop.querySelector('.rm-pop-chips');
    let pinned = null;
    let active = null;

    function fill(cell) {
      titleEl.textContent = cell.dataset.rmTitle || '';
      metaEl.textContent = cell.dataset.rmMeta || '';
      const focus = cell.dataset.rmFocus || '';
      focusEl.textContent = focus;
      focusEl.hidden = !focus;
      const raw = cell.dataset.rmSessions || '';
      const sessions = raw ? raw.split('|').filter(Boolean) : [];
      chipsEl.replaceChildren(...sessions.map((s) => {
        const span = document.createElement('span');
        span.className = 'rm-chip';
        span.textContent = s;
        return span;
      }));
      chipsEl.hidden = !sessions.length;
    }

    function place(cell) {
      pop.hidden = false;
      const wr = wrap.getBoundingClientRect();
      const cr = cell.getBoundingClientRect();
      const pr = pop.getBoundingClientRect();
      const gap = 8;
      let left = cr.left - wr.left + (cr.width - pr.width) / 2;
      left = Math.max(0, Math.min(left, wr.width - pr.width));
      let top = cr.top - wr.top - pr.height - gap;
      if (cr.top - pr.height - gap < 8) {
        top = cr.bottom - wr.top + gap;
      }
      pop.style.left = `${Math.round(left)}px`;
      pop.style.top = `${Math.round(top)}px`;
    }

    function show(cell) {
      if (active && active !== cell) active.removeAttribute('aria-describedby');
      active = cell;
      cell.setAttribute('aria-describedby', pop.id);
      fill(cell);
      place(cell);
    }

    function hide() {
      pop.hidden = true;
      if (active) {
        active.removeAttribute('aria-describedby');
        active = null;
      }
      if (pinned) {
        pinned.classList.remove('is-selected');
        pinned = null;
      }
    }

    wrap.querySelectorAll('.rm-cell').forEach((cell) => {
      cell.addEventListener('mouseenter', () => { if (!pinned) show(cell); });
      cell.addEventListener('mouseleave', () => { if (!pinned) hide(); });
      cell.addEventListener('focus', () => { if (!pinned) show(cell); });
      cell.addEventListener('blur', () => { if (!pinned) hide(); });
      cell.addEventListener('click', () => {
        if (pinned === cell) { hide(); return; }
        if (pinned) pinned.classList.remove('is-selected');
        pinned = cell;
        cell.classList.add('is-selected');
        show(cell);
      });
    });

    document.addEventListener('click', (e) => { if (pinned && !wrap.contains(e.target)) hide(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !pop.hidden) hide(); });
  });
})();
