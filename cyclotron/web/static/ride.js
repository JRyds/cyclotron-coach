// Activity page: the ride chart (self-drawn SVG, as the Home charts are), the route map (Leaflet on free dark tiles,
// no key), the power curve, the tabs and More stats, and the switches (Stats: Power W | W/kg, heart rate bpm | % max;
// Chart settings: W | Zones, bpm | Zones, where Zones colours the line and the route by zone, as v1's activity.js does). Data comes from #ride-data and #curve-data, already worked out
// on the server. Without this script the Chart figures table and every tab's table still read.
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const W = 600, H = 200;
  const el = (name, attrs, parent) => { const e = document.createElementNS(NS, name); Object.entries(attrs || {}).forEach(([k, v]) => e.setAttribute(k, v)); if (parent) parent.appendChild(e); return e; };
  const $ = id => document.getElementById(id);
  const json = id => { const n = $(id); try { return n ? JSON.parse(n.textContent) : null; } catch (e) { return null; } };
  const clock = s => { s = Math.round(s); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
  const COLOUR = { elevation: 'var(--chart-elevation)', power: 'var(--chart-power)', hr: 'var(--chart-hr)', cadence: 'var(--chart-cadence)', speed: 'var(--chart-speed)' };
  const UNIT = { elevation: ['Elevation', 'm', 0], power: ['Power', 'W', 0], hr: ['Heart Rate', 'bpm', 0], cadence: ['Cadence', 'rpm', 0], speed: ['Speed', 'km/h', 1] };

  // Two separate sets of buttons. Stats and Laps have the units: Power W | W/kg, heart rate bpm | % max (v1 activity.js;
  // they swap the figures that carry data-alt). Chart settings only choose how each line is drawn: W or Zones, bpm or
  // Zones. Neither set changes the other. The chart's pop-out always shows W with W/kg and bpm with % max.
  const unit = { power: 'w', hr: 'bpm' };
  const zone = { power: false, hr: false };
  // The choices are remembered between rides in this browser. A saved choice the ride can't show (W/kg without a
  // weight, % max without a max HR, Zones without zone limits) is left out.
  const STORE = 'cyclotron.rideChart';
  const saved = () => { try { return JSON.parse(localStorage.getItem(STORE) || 'null') || {}; } catch (e) { return {}; } };
  const remember = () => { try { localStorage.setItem(STORE, JSON.stringify({ power: unit.power, hr: unit.hr, zones: { ...zone } })); } catch (e) { /* storage off: lasts for this page only */ } };
  function restoreUnits(data) {
    const was = saved(), zones = was.zones || {};
    if (was.power === 'wkg' && data.weight) unit.power = 'wkg';
    if (was.hr === 'pct' && data.max_hr) unit.hr = 'pct';
    zone.power = zones.power === true && !!data.power_starts;
    zone.hr = zones.hr === true && !!data.hr_floors;
  }
  function applySwitches() {
    document.querySelectorAll('.sw[data-switch]').forEach(e => {
      if (e.dataset.main === undefined) e.dataset.main = e.textContent;
      const k = e.dataset.switch;
      e.textContent = (k === 'power' && unit.power === 'wkg') || (k === 'hr' && unit.hr === 'pct') ? e.dataset.alt : e.dataset.main;
    });
    document.querySelectorAll('[data-unit-switch]').forEach(g => g.querySelectorAll('button[data-value]').forEach(b =>
      b.setAttribute('aria-pressed', String(b.dataset.value === unit[g.dataset.unitSwitch]))));
    document.querySelectorAll('[data-chart-switch]').forEach(g => g.querySelectorAll('button[data-value]').forEach(b =>
      b.setAttribute('aria-pressed', String((b.dataset.value === 'zones') === zone[g.dataset.chartSwitch]))));
  }
  // Zone colour variable of a raw reading, from the limits in force on the ride day (science zones.py): heart rate
  // floors [Z1..Z5, max], power starts of Z2..Z7. Below Z1 and coasting are grey; above max HR is Z5's colour.
  function zoneVar(key, v, data) {
    if (v === null || v === undefined) return null;
    if (key === 'hr') {
      const f = data.hr_floors; if (!f) return null;
      if (v < f[0]) return '--z0';
      for (let z = 4; z >= 0; z--) if (v >= f[z]) return '--z' + (z + 1);
      return '--z1';
    }
    const s = data.power_starts; if (!s) return null;
    return v <= 0 ? '--z0' : '--pz' + (1 + s.filter(x => v >= x).length);
  }

  // ---------- tabs and More stats ----------
  function tabs() {
    const root = $('ride-tabs'); if (!root) return;
    const list = root.querySelector('.tablist'), buttons = Array.from(list.querySelectorAll('[role=tab]'));
    list.hidden = false;
    const show = (b, focus) => {
      buttons.forEach(x => { const on = x === b; x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1; $(x.getAttribute('aria-controls')).hidden = !on; });
      if (focus) b.focus();
    };
    root.querySelectorAll('.tab-heading').forEach(h => h.classList.add('visually-hidden'));
    buttons.forEach((b, i) => {
      b.addEventListener('click', () => show(b));
      b.addEventListener('keydown', e => {
        const to = e.key === 'ArrowRight' ? (i + 1) % buttons.length : e.key === 'ArrowLeft' ? (i + buttons.length - 1) % buttons.length : e.key === 'Home' ? 0 : e.key === 'End' ? buttons.length - 1 : null;
        if (to !== null) { e.preventDefault(); show(buttons[to], true); }
      });
    });
    show(buttons[0]);
    document.querySelectorAll('[data-more]').forEach(t => t.addEventListener('click', () => {
      const body = $(t.getAttribute('aria-controls')), open = body.hidden; body.hidden = !open;
      t.setAttribute('aria-expanded', String(open)); t.textContent = open ? 'Fewer stats' : 'More stats';
    }));
  }

  // ---------- chart ----------
  function chart(data) {
    const svg = $('ride-chart'), box = $('ride-chart-box'), pop = $('chart-popout'); if (!svg || !data.series) return;
    const keys = Object.keys(data.series);
    const shown = new Set(Array.from(document.querySelectorAll('[data-line][aria-pressed=true]')).map(b => b.dataset.line));
    let smooth = 30, byDistance = false, at = null, mapDot = null;
    const n = data.series[keys[0]].length;
    const chips = $('chart-lines'); chips.hidden = false; $('chart-help').hidden = false; $('chart-controls').hidden = false;
    const seg = document.querySelector('[data-smoothing]');
    const press = () => seg.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(Number(b.dataset.value) === smooth)));
    press();

    const smoothed = (key) => {
      const v = data.series[key]; if (key === 'elevation') return v;
      const win = Math.max(1, Math.round(smooth / data.step)); if (win === 1) return v;
      const out = new Array(v.length).fill(null);
      for (let i = 0; i < v.length; i++) {
        let s = 0, c = 0; for (let j = Math.max(0, i - win + 1); j <= i; j++) if (v[j] !== null) { s += v[j]; c++; }
        out[i] = c ? s / c : null;
      }
      return out;
    };
    const xs = () => {
      if (byDistance && data.km) { const last = data.km.filter(k => k !== null).pop() || 1; return data.km.map(k => k === null ? null : k / last * W); }
      return Array.from({ length: n }, (_, i) => i / Math.max(1, n - 1) * W);
    };
    let X = xs(), lines = {};
    const value = (key, i) => { const v = lines[key] && lines[key][i]; return v === null || v === undefined ? null : (key === 'speed' ? v * 3.6 : v); };
    // The pop-out's second figure: power with W/kg (needs a weight), heart rate with % of max (needs a max HR).
    const extra = (k, v) => k === 'power' && data.weight ? ' · ' + (v / data.weight).toFixed(2) + ' W/kg' : k === 'hr' && data.max_hr ? ' · ' + Math.round(v * 100 / data.max_hr) + ' % max' : '';
    const zoned = k => (k === 'power' || k === 'hr') && zone[k] && !!(k === 'power' ? data.power_starts : data.hr_floors);
    const routeKey = () => (zoned('power') && lines.power && shown.has('power') ? 'power' : zoned('hr') && lines.hr && shown.has('hr') ? 'hr' : null);

    function draw() {
      svg.replaceChildren(); X = xs(); lines = {};
      keys.forEach(k => { lines[k] = smoothed(k); });
      const bg = el('g', {}, svg), fg = el('g', {}, svg);
      for (let g = 1; g < 4; g++) el('line', { x1: 0, x2: W, y1: H * g / 4, y2: H * g / 4, stroke: 'var(--line)', 'stroke-width': 1, 'vector-effect': 'non-scaling-stroke' }, bg);
      keys.filter(k => shown.has(k)).forEach(k => {
        const v = lines[k].filter(x => x !== null); if (!v.length) return;
        let lo = Math.min(...v), hi = Math.max(...v); if (hi - lo < 1e-6) { hi = lo + 1; }
        const y = x => H - 4 - (x - lo) / (hi - lo) * (H - 12);
        let d = '', pen = false, first = null, last = null;
        lines[k].forEach((x, i) => { if (x === null || X[i] === null) { pen = false; return; } d += (pen ? 'L' : 'M') + X[i].toFixed(1) + ' ' + y(x).toFixed(1); pen = true; if (first === null) first = X[i]; last = X[i]; });
        if (k === 'elevation') { el('path', { d: d + `L${last} ${H}L${first} ${H}Z`, fill: 'var(--chart-elevation-behind)', stroke: 'none' }, bg); return; }
        if (zoned(k)) zonePaths(k, y, fg);
        else el('path', { d, fill: 'none', stroke: COLOUR[k], 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'stroke-linejoin': 'round' }, fg);
        const av = k === 'cadence' ? v.filter(x => x > 0) : v; if (!av.length) return;
        const avg = av.reduce((a, b) => a + b, 0) / av.length;
        el('line', { x1: 0, x2: W, y1: y(avg), y2: y(avg), stroke: COLOUR[k], 'stroke-width': 1, 'stroke-dasharray': '4 3', opacity: 0.6, 'vector-effect': 'non-scaling-stroke' }, fg);
      });
      data.stops.forEach(s => { if (X[s.at] !== null && X[s.at] !== undefined) el('line', { x1: X[s.at], x2: X[s.at], y1: 0, y2: H, stroke: 'var(--gold)', 'stroke-width': 2, 'stroke-dasharray': '2 3', 'vector-effect': 'non-scaling-stroke' }, bg); });
      cursor = el('line', { x1: 0, x2: 0, y1: 0, y2: H, stroke: 'var(--text)', 'stroke-width': 1, 'vector-effect': 'non-scaling-stroke', visibility: 'hidden' }, svg);
      axis();
      if (window.rideMapZones) { const k = routeKey(); window.rideMapZones(k ? lines[k].map(v => zoneVar(k, v, data)) : null, k); }
    }
    // A line drawn in the colour of the zone each point falls in: one path per run of the same zone, each run
    // starting at the last point of the one before so the line has no gaps.
    function zonePaths(k, y, parent) {
      let run = null, name = null, prev = null;
      const flush = () => { if (run) el('path', { d: run, fill: 'none', stroke: 'var(' + name + ')', 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'stroke-linejoin': 'round' }, parent); run = null; };
      lines[k].forEach((v, i) => {
        if (v === null || X[i] === null) { flush(); prev = null; return; }
        const z = zoneVar(k, v, data), pt = X[i].toFixed(1) + ' ' + y(v).toFixed(1);
        if (z !== name) { flush(); name = z; run = (prev ? 'M' + prev + 'L' : 'M') + pt; } else run += 'L' + pt;
        prev = pt;
      });
      flush();
    }
    let cursor = null;
    function axis() {
      const a = $('chart-axis'); a.replaceChildren();
      for (let i = 0; i < 5; i++) {
        const f = i / 4, s = document.createElement('span'); s.className = 'text-label'; s.style.left = (f * 100) + '%';
        if (byDistance && data.km) { const last = data.km.filter(k => k !== null).pop() || 0; s.textContent = (last * f).toFixed(last * f >= 10 ? 0 : 1) + ' km'; }
        else s.textContent = clock(f * (n - 1) * data.step);
        a.appendChild(s);
      }
    }
    function show(i) {
      i = Math.max(0, Math.min(n - 1, i)); at = i;
      cursor.setAttribute('x1', X[i]); cursor.setAttribute('x2', X[i]); cursor.setAttribute('visibility', 'visible');
      pop.replaceChildren(); pop.hidden = false;
      const head = document.createElement('b'); head.textContent = clock(i * data.step) + (data.km && data.km[i] !== null ? ' · ' + data.km[i].toFixed(1) + ' km' : ''); pop.appendChild(head);
      keys.filter(k => shown.has(k)).forEach(k => {
        const v = value(k, i); if (v === null) return;
        const s = document.createElement('span'); const u = UNIT[k]; s.textContent = u[0] + ' ' + v.toFixed(u[2]) + ' ' + u[1] + extra(k, v); pop.appendChild(s);
      });
      const stop = data.stops.find(s => i >= s.at && i * data.step <= s.at * data.step + s.seconds);
      if (stop) { const s = document.createElement('span'); s.className = 'stop'; s.textContent = 'Stopped ' + Math.round(stop.seconds / 60) + ' min'; pop.appendChild(s); }
      const f = X[i] / W; pop.style.left = ''; pop.style.right = '';
      if (f > 0.6) pop.style.right = ((1 - f) * 100 + 1) + '%'; else pop.style.left = (f * 100 + 1) + '%';
      if (window.rideMapDot) window.rideMapDot(i);
    }
    function hide() { cursor.setAttribute('visibility', 'hidden'); pop.hidden = true; at = null; if (window.rideMapDot) window.rideMapDot(null); }
    function nearest(clientX) {
      const r = svg.getBoundingClientRect(), x = (clientX - r.left) / r.width * W;
      let best = 0, d = Infinity; for (let i = 0; i < n; i++) { if (X[i] === null) continue; const e = Math.abs(X[i] - x); if (e < d) { d = e; best = i; } }
      return best;
    }
    box.addEventListener('mousemove', e => show(nearest(e.clientX)));
    box.addEventListener('mouseleave', hide);
    box.addEventListener('touchstart', e => show(nearest(e.touches[0].clientX)), { passive: true });
    box.addEventListener('touchmove', e => show(nearest(e.touches[0].clientX)), { passive: true });
    box.addEventListener('touchend', hide);
    box.tabIndex = 0;
    box.addEventListener('keydown', e => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') { if (e.key === 'Escape') hide(); return; }
      e.preventDefault(); show((at === null ? Math.floor(n / 2) : at) + (e.key === 'ArrowRight' ? 1 : -1) * Math.max(1, Math.round(n / 100)));
    });
    box.addEventListener('blur', hide);
    chips.querySelectorAll('[data-line]').forEach(b => b.addEventListener('click', () => {
      const on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', String(on)); on ? shown.add(b.dataset.line) : shown.delete(b.dataset.line); draw();
    }));
    const ax = chips.querySelector('[data-axis]');
    if (ax) ax.addEventListener('click', () => { byDistance = ax.getAttribute('aria-pressed') !== 'true'; ax.setAttribute('aria-pressed', String(byDistance)); draw(); });
    seg.querySelectorAll('button').forEach(b => b.addEventListener('click', () => { smooth = Number(b.dataset.value); press(); draw(); }));
    document.querySelectorAll('[data-unit-switch]').forEach(g => g.addEventListener('click', e => {
      const b = e.target.closest('button[data-value]'); if (!b || b.disabled) return;
      unit[g.dataset.unitSwitch] = b.dataset.value; remember(); applySwitches(); draw();
    }));
    document.querySelectorAll('[data-chart-switch]').forEach(g => g.addEventListener('click', e => {
      const b = e.target.closest('button[data-value]'); if (!b || b.disabled) return;
      zone[g.dataset.chartSwitch] = b.dataset.value === 'zones'; remember(); applySwitches(); draw();
    }));
    restoreUnits(data); applySwitches();
    draw();
  }

  // ---------- map ----------
  function map(data) {
    const holder = $('route-map'); if (!holder || !data.route || !window.L) return;
    const pts = data.route.map((p, i) => p ? { p, i } : null).filter(Boolean);
    const m = L.map(holder, { scrollWheelZoom: false, attributionControl: true });
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', { maxZoom: 18, subdomains: 'abcd',
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors © <a href="https://carto.com/attributions">CARTO</a>' }).addTo(m);
    const line = L.polyline(pts.map(x => x.p), { color: '#5cd6ff', weight: 4, opacity: 0.95 }).addTo(m);
    const zoneLayer = L.layerGroup().addTo(m);
    m.fitBounds(line.getBounds(), { padding: [20, 20] });
    L.circleMarker(pts[0].p, { radius: 7, color: '#fff', weight: 2, fillColor: '#3ecf6e', fillOpacity: 1 }).addTo(m).bindTooltip('Start');
    L.circleMarker(pts[pts.length - 1].p, { radius: 7, color: '#fff', weight: 2, fillColor: '#ff7a4d', fillOpacity: 1 }).addTo(m).bindTooltip('Finish');
    data.stops.forEach(s => { const p = data.route[s.at]; if (p) L.circleMarker(p, { radius: 5, color: '#191919', weight: 1, fillColor: '#f2b134', fillOpacity: 1 }).addTo(m).bindTooltip('Stopped ' + Math.round(s.seconds / 60) + ' min'); });
    // The route by zone (Zones switch on power or heart rate), with v1's legend bar; `vars` is one zone colour variable
    // per chart point, null for the plain route. A run of one zone ends where the next begins, so there are no gaps.
    const legend = $('map-legend');
    window.rideMapZones = (vars, key) => {
      zoneLayer.clearLayers(); line.setStyle({ opacity: vars ? 0 : 0.95 });
      if (!vars) { if (legend) legend.hidden = true; return; }
      const css = getComputedStyle(document.documentElement);
      let run = [], name = null, last = null;
      const flush = () => { if (run.length > 1) L.polyline(run, { color: css.getPropertyValue(name || '--accent').trim(), weight: 4, opacity: 0.95, interactive: false }).addTo(zoneLayer); };
      data.route.forEach((p, i) => {
        if (!p) return;
        const z = vars[i] || name;
        if (z !== name) { flush(); run = last ? [last] : []; name = z; }
        run.push(p); last = p;
      });
      flush();
      if (!legend) return;
      const words = key === 'power' ? ['Less power', 'More power', ['pz1', 'pz2', 'pz3', 'pz4', 'pz5', 'pz6', 'pz7']] : ['Lower heart rate', 'Higher heart rate', ['z1', 'z2', 'z3', 'z4', 'z5']];
      const bar = document.createElement('span'); bar.className = 'legend-bar'; bar.setAttribute('aria-hidden', 'true');
      words[2].forEach(c => { const x = document.createElement('span'); x.className = c; bar.appendChild(x); });
      const lo = document.createElement('span'), hi = document.createElement('span'); lo.textContent = words[0]; hi.textContent = words[1];
      legend.replaceChildren(document.createTextNode('Route colour: '), lo, bar, hi); legend.hidden = false;
    };
    let dot = null;
    window.rideMapDot = i => {
      const p = i === null ? null : data.route[i];
      if (!p) { if (dot) { dot.remove(); dot = null; } return; }
      if (!dot) dot = L.circleMarker(p, { radius: 6, color: '#191919', weight: 2, fillColor: '#fff', fillOpacity: 1, interactive: false }).addTo(m); else dot.setLatLng(p);
    };
  }

  // ---------- power curve ----------
  function curve() {
    const d = json('curve-data'), svg = $('curve-chart'); if (!d || !svg) return;
    const sel = $('curve-compare'), axis = $('curve-axis'), keyText = $('curve-key');
    const secs = d.curve.map(c => c.seconds), lx = s => Math.log(s), lo = lx(secs[0]), hi = lx(secs[secs.length - 1]) || 1;
    const X = s => (lx(s) - lo) / (hi - lo || 1) * W;
    function draw() {
      svg.replaceChildren();
      const key = sel ? sel.value : '', against = key ? d.curve.map(c => c.compare[key]) : [];
      const all = d.curve.map(c => c.watts).concat(against.filter(Boolean)), top = Math.max(...all) * 1.05, y = w => H - 4 - w / top * (H - 12);
      for (let g = 1; g < 4; g++) el('line', { x1: 0, x2: W, y1: H * g / 4, y2: H * g / 4, stroke: 'var(--line)', 'stroke-width': 1, 'vector-effect': 'non-scaling-stroke' }, svg);
      const path = vals => vals.map((v, i) => v ? (i && vals[i - 1] ? 'L' : 'M') + X(secs[i]).toFixed(1) + ' ' + y(v).toFixed(1) : '').join('');
      const mine = path(d.curve.map(c => c.watts));
      el('path', { d: mine + `L${W} ${H}L0 ${H}Z`, fill: 'var(--chart-curve-fill)', stroke: 'none' }, svg);
      if (key) el('path', { d: path(against), fill: 'none', stroke: 'var(--muted)', 'stroke-width': 2, 'stroke-dasharray': '5 3', 'vector-effect': 'non-scaling-stroke' }, svg);
      el('path', { d: mine, fill: 'none', stroke: 'var(--chart-power)', 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke' }, svg);
      if (key) {
        const records = d.curve.filter(c => c.compare[key] && c.watts >= c.compare[key]).map(c => c.duration);
        keyText.hidden = false;
        keyText.textContent = 'Dashed: your best for each duration over ' + d.compare[key].toLowerCase() + ', including this ride' + (records.length ? '. Matches or sets the best at ' + records.join(', ') + '.' : '.');
      } else keyText.hidden = true;
    }
    axis.replaceChildren();
    [[1, '1 s'], [60, '1 min'], [300, '5 min'], [1200, '20 min'], [3600, '1 h']].filter(([s]) => s >= secs[0] && s <= secs[secs.length - 1]).forEach(([s, t]) => {
      const e = document.createElement('span'); e.className = 'text-label'; e.style.left = (X(s) / W * 100) + '%'; e.textContent = t; axis.appendChild(e);
    });
    if (sel) sel.addEventListener('change', draw);
    draw();
    const tab = $('tab-curve'); if (tab) tab.addEventListener('click', draw);
  }

  const data = json('ride-data') || {};
  tabs(); curve();
  if (data.series) { map(data); chart(data); }
})();
