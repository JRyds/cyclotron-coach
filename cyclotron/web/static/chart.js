// Figure history chart cursor (v1 cardchart.js, rewritten for v2): mouse, touch and the arrow keys move a line
// to the nearest point, with a pop-out of its date and value. A sideways drag moves it and an up-down drag still
// scrolls (touch-action: pan-y). The table under the chart stays the text version.
(function () {
  'use strict';
  function start(root) { root.querySelectorAll('.rchart-plot[data-cursor]').forEach(cursor); }
  window.figureChart = start;  // static/popout.js starts the chart in a pop-out it has just filled
  function cursor(plot) {
    const points = JSON.parse(plot.dataset.cursor);
    const marker = plot.querySelector('.rchart-cursor'), pop = plot.querySelector('.chart-popout');
    let at = null;

    function show(i) {
      at = i;
      const p = points[i];
      pop.replaceChildren();
      const head = document.createElement('b'); head.textContent = p.date; pop.appendChild(head);
      const row = document.createElement('span'); row.textContent = p.value; pop.appendChild(row);
      (p.extra || []).forEach(t => { const s = document.createElement('span'); s.textContent = t; pop.appendChild(s); });
      marker.style.left = (p.x * 100).toFixed(2) + '%';
      marker.hidden = false;
      pop.hidden = false;
      const width = plot.clientWidth, px = p.x * width;
      const left = px + 12 + pop.offsetWidth > width ? px - 12 - pop.offsetWidth : px + 12;
      pop.style.left = Math.max(0, left) + 'px';
    }

    function hide() { at = null; marker.hidden = true; pop.hidden = true; }

    function nearest(clientX) {
      const rect = plot.getBoundingClientRect();
      const share = (clientX - rect.left) / rect.width;
      let best = 0;
      points.forEach((p, i) => { if (Math.abs(p.x - share) < Math.abs(points[best].x - share)) best = i; });
      return best;
    }

    plot.addEventListener('pointermove', (e) => show(nearest(e.clientX)));
    plot.addEventListener('pointerdown', (e) => show(nearest(e.clientX)));
    plot.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') hide(); });
    plot.addEventListener('keydown', (e) => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;
      e.preventDefault();
      let i = at == null ? points.length - 1 : at;
      if (e.key === 'ArrowLeft') i -= 1; else if (e.key === 'ArrowRight') i += 1;
      else if (e.key === 'Home') i = 0; else i = points.length - 1;
      show(Math.max(0, Math.min(points.length - 1, i)));
    });
    plot.addEventListener('blur', () => { if (!plot.matches(':hover')) hide(); });
  }
  start(document);
})();
