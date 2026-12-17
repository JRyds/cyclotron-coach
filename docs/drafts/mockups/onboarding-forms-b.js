/* Reusable form renderers and validators for onboarding steps 5-7 and Settings. */
window.ONB_FORMS = window.ONB_FORMS || {};
(() => {
  const O = window.ONB;
  const opts = (list, cur, blank) => {
    let h = blank !== undefined ? `<option value="">${O.esc(blank)}</option>` : '';
    return h + list.map(v => `<option value="${O.esc(v)}"${v === cur ? ' selected' : ''}>${O.esc(v)}</option>`).join('');
  };

  /* ---------- Step 5: Goals ---------- */
  function mountStep5(root, data, onChange, errBoxId) {
    const state = {
      no_goal: Boolean(data.no_goal),
      main_index: typeof data.main_index === 'number' ? data.main_index : 0,
      goals: (data.goals || []).map(g => Object.assign({
        kind: 'A figure', measure: '', target: '', event_name: '', event_type: 'Sportive or gran fondo',
        distance: '', climbing: '', text: '', by: ''
      }, g))
    };
    const render = () => {
      if (state.main_index >= state.goals.length) state.main_index = 0;
      root.innerHTML = `
        <p><label class="check"><input type="checkbox" id="s5-nogoal"${state.no_goal ? ' checked' : ''}> No goal for now ${O.ctag('New', 'lets you skip goals')}</label></p>
        <div id="s5-rows"${state.no_goal ? ' hidden' : ''}>
          ${state.goals.map((g, i) => {
            const unit = g.measure === 'Weight' ? 'kg' : 'W';
            return `<fieldset class="item-group" data-idx="${i}">
              <div class="item-head"><legend>Goal ${i + 1}</legend>
                <button type="button" class="secondary" data-del="${i}">Remove</button></div>
              <div class="form-row"><label for="g-kind-${i}">Kind of goal ${O.ctag('Changed', 'A figure, An event, Something else')}</label>
                <div class="form-field"><select id="g-kind-${i}" data-f="kind">${opts(O.GOAL_KINDS, g.kind)}</select></div></div>
              <div${g.kind === 'A figure' ? '' : ' hidden'}>
                <div class="form-row"><label for="g-m-${i}">Which figure ${O.ctag('Changed', 'Other dropped')}</label>
                  <div class="form-field"><select id="g-m-${i}" data-f="measure">${opts(O.GOAL_MEASURES, g.measure, 'Choose')}</select></div></div>
                <div class="form-row"><label for="g-t-${i}">Target ${O.ctag('Changed', 'number with unit, limits checked')}</label>
                  <div class="form-field"><span class="with-unit"><input id="g-t-${i}" type="text" class="field-short" inputmode="decimal" data-f="target" value="${O.esc(g.target)}"><span class="unit" aria-hidden="true">${unit}</span></span>
                    <p class="field-help">${unit === 'kg' ? '30–200 kg' : '30–600 W'}</p></div></div>
              </div>
              <div${g.kind === 'An event' ? '' : ' hidden'}>
                <div class="form-row"><label for="g-en-${i}">Event name ${O.ctag('New', '60 chars')}</label>
                  <div class="form-field"><input id="g-en-${i}" type="text" data-f="event_name" value="${O.esc(g.event_name)}"></div></div>
                <div class="form-row"><label for="g-et-${i}">Type of event ${O.ctag('New')}</label>
                  <div class="form-field"><select id="g-et-${i}" data-f="event_type">${opts(O.EVENT_TYPES, g.event_type)}</select></div></div>
                <div class="form-row"><label for="g-dist-${i}">Distance (km) ${O.ctag('New', 'optional, 1–1,000')}</label>
                  <div class="form-field"><span class="with-unit"><input id="g-dist-${i}" type="text" class="field-short" inputmode="numeric" data-f="distance" value="${O.esc(g.distance)}"><span class="unit" aria-hidden="true">km</span></span></div></div>
                <div class="form-row"><label for="g-cl-${i}">Climbing (m) ${O.ctag('New', 'optional, 0–20,000')}</label>
                  <div class="form-field"><span class="with-unit"><input id="g-cl-${i}" type="text" class="field-short" inputmode="numeric" data-f="climbing" value="${O.esc(g.climbing)}"><span class="unit" aria-hidden="true">m</span></span></div></div>
              </div>
              <div${g.kind === 'Something else' ? '' : ' hidden'}>
                <div class="form-row"><label for="g-txt-${i}">Your goal in a few words ${O.ctag('Changed', '120 chars max')}</label>
                  <div class="form-field"><input id="g-txt-${i}" type="text" data-f="text" value="${O.esc(g.text)}"><p class="field-help">Up to 120 characters.</p></div></div>
              </div>
              <div class="form-row"><label for="g-by-${i}">By (date) ${O.ctag('Changed', 'now required, after today')}</label>
                <div class="form-field"><input id="g-by-${i}" type="date" class="field-date" data-f="by" value="${O.esc(g.by)}"></div></div>
              <div class="form-row"><label>Main goal ${O.ctag('New', 'one across all goals')}</label>
                <div class="form-field"><label class="check"><input type="radio" name="main_goal_${root.id}" value="${i}"${state.main_index === i ? ' checked' : ''}> This is my main goal</label></div></div>
            </fieldset>`;
          }).join('')}
          <div class="item-add-row"><button type="button" class="secondary" id="s5-add">Add a goal</button>
            <span class="text-label">${state.goals.length} of 3 goals</span></div>
        </div>`;
      root.querySelector('#s5-nogoal').addEventListener('change', e => {
        state.no_goal = e.target.checked; onChange(state); render();
      });
      root.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', () => {
        state.goals.splice(+b.dataset.del, 1); onChange(state); render();
      }));
      root.querySelectorAll(`input[name="main_goal_${root.id}"]`).forEach(r => r.addEventListener('change', () => {
        state.main_index = +r.value; onChange(state);
      }));
      root.querySelectorAll('fieldset[data-idx]').forEach(fs => {
        const g = state.goals[+fs.dataset.idx];
        fs.querySelectorAll('[data-f]').forEach(el => el.addEventListener(el.tagName === 'SELECT' ? 'change' : 'input', () => {
          g[el.dataset.f] = el.value; onChange(state);
          if (el.dataset.f === 'kind' || el.dataset.f === 'measure') render();
        }));
      });
      const add = root.querySelector('#s5-add');
      if (add) add.addEventListener('click', () => {
        if (state.goals.length >= 3) { O.showErrors(errBoxId, ['You can add at most 3 goals.']); return; }
        O.showErrors(errBoxId, []);
        state.goals.push({ kind: 'A figure', measure: '', target: '', event_name: '', event_type: 'Sportive or gran fondo', distance: '', climbing: '', text: '', by: '' });
        onChange(state); render();
      });
    };
    render();
    return {
      get: () => state,
      validate: () => {
        if (state.no_goal) return [];
        const errs = [], today = O.todayISO();
        if (!state.goals.length) errs.push('Add at least one goal, or tick "No goal for now".');
        if (state.goals.length > 3) errs.push('At most 3 goals are allowed.');
        state.goals.forEach((g, i) => {
          const n = i + 1;
          if (g.kind === 'A figure') {
            if (!g.measure) errs.push(`Goal ${n}: choose which figure.`);
            const v = Number(g.target);
            const [lo, hi, u] = g.measure === 'Weight' ? [30, 200, 'kg'] : [30, 600, 'W'];
            if (!g.target.trim() || Number.isNaN(v) || v < lo || v > hi) errs.push(`Goal ${n}: target must be between ${lo} and ${hi} ${u}.`);
          } else if (g.kind === 'An event') {
            if (!g.event_name.trim()) errs.push(`Goal ${n}: enter the event name.`);
            else if (g.event_name.trim().length > 60) errs.push(`Goal ${n}: event name must be 60 characters or fewer.`);
            if (!g.event_type) errs.push(`Goal ${n}: choose the type of event.`);
            if (g.distance.trim()) { const d = Number(g.distance); if (Number.isNaN(d) || d < 1 || d > 1000) errs.push(`Goal ${n}: distance must be 1 to 1,000 km.`); }
            if (g.climbing.trim()) { const c = Number(g.climbing); if (Number.isNaN(c) || c < 0 || c > 20000) errs.push(`Goal ${n}: climbing must be 0 to 20,000 m.`); }
          } else {
            if (!g.text.trim()) errs.push(`Goal ${n}: write your goal in a few words.`);
            else if (g.text.trim().length > 120) errs.push(`Goal ${n}: goal text must be 120 characters or fewer.`);
          }
          if (!g.by) errs.push(`Goal ${n}: enter a By (date).`);
          else if (g.by <= today) errs.push(`Goal ${n}: By (date) must be after today.`);
        });
        return errs;
      }
    };
  }

  /* ---------- Step 6: Injuries ---------- */
  function mountStep6(root, data, onChange, errBoxId) {
    const state = {
      has_injury: data.has_injury || '',
      rows: (data.rows || []).map(r => Object.assign({ area: '', area_other: '', status: 'Now', note: '' }, r))
    };
    const render = () => {
      root.innerHTML = `
        <fieldset class="choice-grid two-col">
          <legend>Any injury or pain that affects your riding? ${O.ctag('Changed', 'Yes / No now required')}</legend>
          ${['Yes', 'No'].map(v => `<label class="choice"><input type="radio" name="has_inj_${root.id}" value="${v}"${state.has_injury === v ? ' checked' : ''}> ${v}</label>`).join('')}
        </fieldset>
        <div id="s6-rows"${state.has_injury === 'Yes' ? '' : ' hidden'}>
          ${state.rows.map((r, i) => `<fieldset class="item-group" data-idx="${i}">
            <div class="item-head"><legend>Injury ${i + 1}${r.area ? ': ' + O.esc(r.area) : ''}</legend>
              <button type="button" class="secondary" data-del="${i}">Remove</button></div>
            <div class="form-row"><label for="i-area-${i}">Where ${O.ctag('Changed', 'was free text, now a choice')}</label>
              <div class="form-field"><select id="i-area-${i}" data-f="area">${opts(O.INJURY_AREAS, r.area, 'Choose')}</select></div></div>
            <div class="form-row"${r.area === 'Other' ? '' : ' hidden'}><label for="i-oth-${i}">Where exactly ${O.ctag('New', 'only for Other, 40 chars')}</label>
              <div class="form-field"><input id="i-oth-${i}" type="text" data-f="area_other" value="${O.esc(r.area_other)}"><p class="field-help">Up to 40 characters.</p></div></div>
            <div class="form-row"><label for="i-st-${i}">Now or in the past ${O.ctag('Same as today')}</label>
              <div class="form-field"><select id="i-st-${i}" data-f="status">${opts(['Now', 'In the past'], r.status || 'Now')}</select></div></div>
            <div class="form-row"><label for="i-n-${i}">What makes it worse, or what to avoid ${O.ctag('Changed', '100 chars max')}</label>
              <div class="form-field"><input id="i-n-${i}" type="text" data-f="note" value="${O.esc(r.note)}"><p class="field-help">Optional. Up to 100 characters.</p></div></div>
          </fieldset>`).join('')}
          <div class="item-add-row"><button type="button" class="secondary" id="s6-add">Add an injury</button>
            <span class="text-label">${state.rows.length} of 5 injuries</span></div>
        </div>`;
      root.querySelectorAll(`input[name="has_inj_${root.id}"]`).forEach(r => r.addEventListener('change', () => {
        state.has_injury = r.value;
        if (state.has_injury === 'Yes' && !state.rows.length) state.rows.push({ area: '', area_other: '', status: 'Now', note: '' });
        if (state.has_injury === 'No') state.rows = [];
        onChange(state); render();
      }));
      root.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', () => {
        state.rows.splice(+b.dataset.del, 1); onChange(state); render();
      }));
      root.querySelectorAll('fieldset[data-idx]').forEach(fs => {
        const r = state.rows[+fs.dataset.idx];
        fs.querySelectorAll('[data-f]').forEach(el => el.addEventListener(el.tagName === 'SELECT' ? 'change' : 'input', () => {
          r[el.dataset.f] = el.value;
          if (el.dataset.f === 'area') { if (r.area !== 'Other') r.area_other = ''; onChange(state); render(); }
          else onChange(state);
        }));
      });
      const add = root.querySelector('#s6-add');
      if (add) add.addEventListener('click', () => {
        if (state.rows.length >= 5) { O.showErrors(errBoxId, ['You can add at most 5 injuries.']); return; }
        O.showErrors(errBoxId, []);
        state.rows.push({ area: '', area_other: '', status: 'Now', note: '' });
        onChange(state); render();
      });
    };
    render();
    return {
      get: () => state,
      validate: () => {
        const errs = [];
        if (state.has_injury !== 'Yes' && state.has_injury !== 'No') return ['Answer Yes or No for injuries or pain that affect your riding.'];
        if (state.has_injury === 'No') return [];
        if (!state.rows.length) errs.push('Add at least one injury or pain, or choose No.');
        if (state.rows.length > 5) errs.push('At most 5 injuries are allowed.');
        state.rows.forEach((r, i) => {
          if (!r.area) errs.push(`Injury ${i + 1}: choose Where.`);
          if (r.area === 'Other' && !r.area_other.trim()) errs.push(`Injury ${i + 1}: enter Where exactly.`);
          if (r.area_other.trim().length > 40) errs.push(`Injury ${i + 1}: Where exactly must be 40 characters or fewer.`);
          if (!r.status) errs.push(`Injury ${i + 1}: choose Now or In the past.`);
          if (r.note.length > 100) errs.push(`Injury ${i + 1}: note must be 100 characters or fewer.`);
        });
        return errs;
      }
    };
  }

  /* ---------- Step 7: How the coach works with you ---------- */
  function mountStep7(root, data, onChange) {
    const state = Object.assign({
      input_level: 'Suggestions', detail: 'Standard', encouragement: 'Measured',
      intensity_mix: 'Not sure', notes: ''
    }, data || {});
    root.innerHTML = `
      <div class="form-row"><label for="s7-in">What the coach does ${O.ctag('Same as today')}</label>
        <div class="form-field"><select id="s7-in" data-f="input_level">${opts(['Reviews only', 'Questions', 'Suggestions'], state.input_level)}</select>
          <p class="field-help">${O.esc(O.HELP.input_level)}</p></div></div>
      <div class="form-row"><label for="s7-det">Detail ${O.ctag('Same as today')}</label>
        <div class="form-field"><select id="s7-det" data-f="detail">${opts(['Brief', 'Standard', 'Full'], state.detail)}</select>
          <p class="field-help">${O.esc(O.HELP.detail)}</p></div></div>
      <div class="form-row"><label for="s7-enc">Encouragement ${O.ctag('Same as today')}</label>
        <div class="form-field"><select id="s7-enc" data-f="encouragement">${opts(['Measured', 'Moderate', 'Plenty'], state.encouragement)}</select>
          <p class="field-help">${O.esc(O.HELP.encouragement)}</p></div></div>
      <div class="form-row"><label for="s7-mix">Intensity mix ${O.ctag('Same as today', 'moved to step 7')}</label>
        <div class="form-field"><select id="s7-mix" data-f="intensity_mix">${opts(['Pyramidal', 'Polarised', 'Threshold', 'Not sure'], state.intensity_mix)}</select>
          <p class="field-help">${O.esc(O.HELP.intensity_mix)}</p></div></div>
      <div class="form-row"><label for="s7-notes">Anything else the coach should know ${O.ctag('Merged', '3 old boxes into one 500-char box')}</label>
        <div class="form-field"><textarea id="s7-notes" rows="4" data-f="notes">${O.esc(state.notes)}</textarea>
          <p class="char-count" id="s7-cnt"></p></div></div>`;
    const cnt = root.querySelector('#s7-cnt');
    const updateCount = () => {
      const len = state.notes.length;
      cnt.textContent = `${len} / 500 characters`;
      cnt.classList.toggle('over', len > 500);
    };
    updateCount();
    root.querySelectorAll('[data-f]').forEach(el => el.addEventListener(el.tagName === 'SELECT' ? 'change' : 'input', () => {
      state[el.dataset.f] = el.value;
      if (el.dataset.f === 'notes') updateCount();
      onChange(state);
    }));
    return {
      get: () => state,
      validate: () => state.notes.length > 500 ? [`Notes must be 500 characters or fewer (${state.notes.length} entered).`] : []
    };
  }

  Object.assign(window.ONB_FORMS, { mountStep5, mountStep6, mountStep7 });
})();
