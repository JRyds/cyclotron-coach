/* Reusable form renderers and validators for onboarding steps 2-4 and Athlete profile Settings. */
window.ONB_FORMS = window.ONB_FORMS || {};
(() => {
  const O = window.ONB;

  function opts(list, cur, blank) {
    let h = blank !== undefined ? `<option value="">${O.esc(blank)}</option>` : '';
    return h + list.map(v => `<option value="${O.esc(v)}"${v === cur ? ' selected' : ''}>${O.esc(v)}</option>`).join('');
  }
  const optDesc = (group, val) => {
    const d = O.descFor(group, val);
    return d ? `<p class="opt-desc">${O.esc(d)}</p>` : '';
  };

  /* ---------- Step 2: Weekly riding schedule ---------- */
  function mountStep2(root, data, onChange) {
    const state = {
      days: Object.assign({}, data.days || {}),
      trainer: data.trainer || '',
      trainer_other: data.trainer_other || '',
      erg: data.erg || ''
    };
    const render = () => {
      const checkedDays = O.DAYS.filter(d => state.days[d]);
      root.innerHTML = `
        <fieldset class="choice-grid days-grid">
          <legend>Days you can usually ride ${O.ctag('Changed', 'at least 1 required; replaces Long ride day')}</legend>
          ${O.DAYS.map(d => `<label class="choice"><input type="checkbox" data-day="${d}"${state.days[d] ? ' checked' : ''}> <abbr title="${d}">${d.slice(0, 3)}</abbr></label>`).join('')}
        </fieldset>
        ${checkedDays.length ? `<div class="day-time-list" aria-label="Time available per day">
          <p class="field-help" style="margin:0 0 var(--space-1);">Time available each day ${O.ctag('New', 'replaces Your typical week now and Long ride day')}</p>
          ${checkedDays.map(d => `<div class="day-time-row"><label for="t-${d}">${d}</label>
            <select id="t-${d}" data-time="${d}">${opts(O.DAY_TIMES, state.days[d])}</select></div>`).join('')}
        </div>` : ''}
        <div class="form-row"><label for="trainer">Indoor trainer ${O.ctag('Changed', 'was free text, now a choice')}</label>
          <div class="form-field"><select id="trainer">${opts(O.TRAINERS, state.trainer, 'Not set')}</select>${optDesc('trainer', state.trainer)}</div></div>
        <div class="form-row" id="row-trainer-other"${state.trainer === 'Other' ? '' : ' hidden'}>
          <label for="trainer_other">Which trainer ${O.ctag('New', 'only for Other, 40 chars')}</label>
          <div class="form-field"><input id="trainer_other" type="text" value="${O.esc(state.trainer_other)}">
            <p class="field-help">Up to 40 characters.</p></div></div>
        <div class="form-row" id="row-erg"${state.trainer === 'Smart trainer' ? '' : ' hidden'}>
          <label for="erg">Ride workouts in ERG mode? ${O.ctag('Changed', 'hidden unless Smart trainer')}</label>
          <div class="form-field"><select id="erg">${opts(['Yes', 'No'], state.erg, 'Not set')}</select>${optDesc('erg', state.erg)}</div></div>`;
      root.querySelectorAll('[data-day]').forEach(cb => cb.addEventListener('change', () => {
        if (cb.checked) state.days[cb.dataset.day] = state.days[cb.dataset.day] || '1 h';
        else delete state.days[cb.dataset.day];
        onChange(state); render();
      }));
      root.querySelectorAll('[data-time]').forEach(sel => sel.addEventListener('change', () => {
        state.days[sel.dataset.time] = sel.value; onChange(state);
      }));
      root.querySelector('#trainer').addEventListener('change', e => {
        state.trainer = e.target.value;
        if (state.trainer !== 'Other') state.trainer_other = '';
        if (state.trainer !== 'Smart trainer') state.erg = '';
        onChange(state); render();
      });
      const to = root.querySelector('#trainer_other');
      if (to) to.addEventListener('input', () => { state.trainer_other = to.value; onChange(state); });
      const erg = root.querySelector('#erg');
      if (erg) erg.addEventListener('change', () => { state.erg = erg.value; onChange(state); render(); });
    };
    render();
    return {
      get: () => state,
      validate: () => {
        const errs = [];
        if (!Object.keys(state.days).length) errs.push('Pick at least 1 day you can usually ride.');
        if (state.trainer === 'Other') {
          const t = state.trainer_other.trim();
          if (!t) errs.push('Tell us which trainer you use.');
          else if (t.length > 40) errs.push('Which trainer must be 40 characters or fewer.');
        }
        return errs;
      }
    };
  }

  /* ---------- Step 3: Other regular training ---------- */
  function mountStep3(root, data, onChange, errBoxId) {
    const rows = (data.rows || []).map(r => Object.assign({ activity: '', name: '', times: '1', days: [], minutes: '30', legs: '' }, r, { days: [...(r.days || [])] }));
    const render = () => {
      root.innerHTML = (rows.length ? '' : '<p class="empty-hint">No other regular training added. Leave blank if cycling is your only regular activity.</p>') +
        rows.map((r, i) => `
        <fieldset class="item-group" data-idx="${i}">
          <div class="item-head"><legend>Activity ${i + 1}${r.activity ? ': ' + O.esc(r.activity) : ''}</legend>
            <button type="button" class="secondary" data-del="${i}">Remove</button></div>
          <div class="form-row"><label for="s3-act-${i}">Activity ${O.ctag('Changed', 'was free text, now a choice')}</label>
            <div class="form-field"><select id="s3-act-${i}" data-f="activity">${opts(O.OTHER_KINDS, r.activity, 'Choose')}</select></div></div>
          <div class="form-row"${r.activity === 'Other' ? '' : ' hidden'}><label for="s3-name-${i}">Which activity ${O.ctag('New', 'only for Other, 40 chars')}</label>
            <div class="form-field"><input id="s3-name-${i}" type="text" data-f="name" value="${O.esc(r.name)}"><p class="field-help">Up to 40 characters.</p></div></div>
          <div class="form-row"><label for="s3-times-${i}">Times per week ${O.ctag('New')}</label>
            <div class="form-field"><select id="s3-times-${i}" data-f="times">${opts(['1','2','3','4','5','6','7'], String(r.times || '1'))}</select></div></div>
          <fieldset class="choice-grid days-grid"><legend>Usual days ${O.ctag('New', 'optional; max Times per week')}</legend>
            ${O.DAYS.map(d => `<label class="choice"><input type="checkbox" data-s3day="${d}"${r.days.includes(d) ? ' checked' : ''}> <abbr title="${d}">${d.slice(0,3)}</abbr></label>`).join('')}</fieldset>
          <div class="form-row"><label for="s3-min-${i}">Typical length ${O.ctag('New')}</label>
            <div class="form-field"><span class="with-unit"><select id="s3-min-${i}" data-f="minutes">${opts(O.SESSION_MINS, String(r.minutes || '30'))}</select><span class="unit" aria-hidden="true">min</span></span></div></div>
          <div class="form-row"${O.LEG_KINDS.includes(r.activity) ? '' : ' hidden'}><label for="s3-legs-${i}">Does it tire your legs? ${O.ctag('New', 'Strength, Running, Hiking only')}</label>
            <div class="form-field"><select id="s3-legs-${i}" data-f="legs">${opts(['Yes', 'A little', 'No'], r.legs, 'Choose')}</select>${optDesc('legs', r.legs)}</div></div>
        </fieldset>`).join('') + `
        <div class="item-add-row"><button type="button" class="secondary" id="s3-add">Add activity</button>
          <span class="text-label">${rows.length} of 6 activities</span></div>`;
      root.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', () => {
        rows.splice(+b.dataset.del, 1); onChange({ rows }); render();
      }));
      root.querySelectorAll('fieldset[data-idx]').forEach(fs => {
        const r = rows[+fs.dataset.idx];
        fs.querySelectorAll('[data-f]').forEach(el => el.addEventListener(el.tagName === 'SELECT' ? 'change' : 'input', () => {
          r[el.dataset.f] = el.value;
          if (el.dataset.f === 'activity') {
            if (r.activity !== 'Other') r.name = '';
            if (!O.LEG_KINDS.includes(r.activity)) r.legs = '';
            onChange({ rows }); render();
          } else if (el.dataset.f === 'legs') {
            onChange({ rows }); render();
          } else onChange({ rows });
        }));
        fs.querySelectorAll('[data-s3day]').forEach(cb => cb.addEventListener('change', () => {
          const d = cb.dataset.s3day;
          r.days = cb.checked ? [...new Set([...r.days, d])] : r.days.filter(x => x !== d);
          onChange({ rows });
        }));
      });
      root.querySelector('#s3-add').addEventListener('click', () => {
        if (rows.length >= 6) { O.showErrors(errBoxId, ['You can add at most 6 regular activities.']); return; }
        O.showErrors(errBoxId, []);
        rows.push({ activity: '', name: '', times: '1', days: [], minutes: '30', legs: '' });
        onChange({ rows }); render();
      });
    };
    render();
    return {
      get: () => ({ rows: rows.filter(r => r.activity) }),
      validate: () => {
        const errs = [], seen = new Set();
        if (rows.length > 6) errs.push('At most 6 regular activities are allowed.');
        rows.forEach((r, i) => {
          if (!r.activity) return;
          if (seen.has(r.activity)) errs.push(`"${r.activity}" is listed more than once. Pick each activity only once.`);
          seen.add(r.activity);
          if (r.activity === 'Other' && !r.name.trim()) errs.push(`Activity ${i + 1}: enter which activity.`);
          if (r.name.trim().length > 40) errs.push(`Activity ${i + 1}: Which activity must be 40 characters or fewer.`);
          if (r.days.length > Number(r.times)) errs.push(`Activity ${i + 1}: you ticked ${r.days.length} days, which is more than ${r.times} times per week.`);
          if (O.LEG_KINDS.includes(r.activity) && !r.legs) errs.push(`Activity ${i + 1}: answer whether it tires your legs.`);
        });
        return errs;
      }
    };
  }

  /* ---------- Step 4: Holidays & time off ---------- */
  function mountStep4(root, data, onChange, errBoxId) {
    const rows = (data.rows || []).map(r => Object.assign({ from: '', to: '', kind: 'Holiday or travel' }, r));
    const render = () => {
      root.innerHTML = (rows.length ? '' : '<p class="empty-hint">No upcoming time off added. You can add holidays or busy weeks here any time.</p>') +
        rows.map((r, i) => `
        <fieldset class="item-group" data-idx="${i}">
          <div class="item-head"><legend>Time off ${i + 1}</legend>
            <button type="button" class="secondary" data-del="${i}">Remove</button></div>
          <div class="form-row"><label for="s4-from-${i}">From ${O.ctag('New')}</label>
            <div class="form-field"><input id="s4-from-${i}" type="date" class="field-date" data-f="from" value="${O.esc(r.from)}"></div></div>
          <div class="form-row"><label for="s4-to-${i}">To ${O.ctag('New')}</label>
            <div class="form-field"><input id="s4-to-${i}" type="date" class="field-date" data-f="to" value="${O.esc(r.to)}">
              <p class="field-help">On or after From, up to 60 days.</p></div></div>
          <div class="form-row"><label for="s4-kind-${i}">Reason ${O.ctag('New')}</label>
            <div class="form-field"><select id="s4-kind-${i}" data-f="kind">${opts(O.AWAY_KINDS, r.kind)}</select>${optDesc('away_kind', r.kind)}</div></div>
        </fieldset>`).join('') + `
        <div class="item-add-row"><button type="button" class="secondary" id="s4-add">Add time off</button>
          <span class="text-label">${rows.length} of 5 periods</span></div>`;
      O.bindDatePickers(root);
      root.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', () => {
        rows.splice(+b.dataset.del, 1); onChange({ rows }); render();
      }));
      root.querySelectorAll('fieldset[data-idx]').forEach(fs => {
        const r = rows[+fs.dataset.idx];
        fs.querySelectorAll('[data-f]').forEach(el => el.addEventListener('change', () => {
          r[el.dataset.f] = el.value; onChange({ rows });
          if (el.dataset.f === 'kind') render();
        }));
      });
      root.querySelector('#s4-add').addEventListener('click', () => {
        if (rows.length >= 5) { O.showErrors(errBoxId, ['You can add at most 5 time-off periods.']); return; }
        O.showErrors(errBoxId, []);
        rows.push({ from: '', to: '', kind: 'Holiday or travel' });
        onChange({ rows }); render();
      });
    };
    render();
    return {
      get: () => ({ rows }),
      validate: () => {
        const errs = [], today = O.todayISO();
        if (rows.length > 5) errs.push('At most 5 time-off periods are allowed.');
        rows.forEach((r, i) => {
          if (!r.from) errs.push(`Period ${i + 1}: enter a From date.`);
          else if (r.from < today) errs.push(`Period ${i + 1}: From must be today or later.`);
          if (!r.to) errs.push(`Period ${i + 1}: enter a To date.`);
          if (r.from && r.to) {
            const span = O.daysBetween(r.from, r.to);
            if (span < 0) errs.push(`Period ${i + 1}: To must be on or after From.`);
            else if (span > 60) errs.push(`Period ${i + 1}: each period can be at most 60 days (${span} days entered).`);
          }
          if (!r.kind) errs.push(`Period ${i + 1}: choose a Reason.`);
        });
        return errs;
      }
    };
  }

  Object.assign(window.ONB_FORMS, { mountStep2, mountStep3, mountStep4 });
})();
