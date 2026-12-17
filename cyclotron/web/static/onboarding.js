/* Progressive enhancement for v2 Onboarding wizard, Settings > What the coach knows, and Start again. */
(() => {
  const LEG_ACTS = new Set(['strength', 'running', 'hiking']);

  // Step 2: day checkboxes toggle per-day time dropdowns; trainer toggles Other/ERG
  document.querySelectorAll('[data-onb-step="2"]').forEach(root => {
    root.querySelectorAll('[data-day-toggle]').forEach(cb => {
      const day = cb.dataset.dayToggle;
      const row = root.querySelector(`[data-day-row="${day}"]`);
      const sel = row && row.querySelector('select');
      const sync = () => {
        if (!row || !sel) return;
        row.hidden = !cb.checked;
        sel.disabled = !cb.checked;
        if (cb.checked && !sel.value) sel.value = '60';
      };
      cb.addEventListener('change', sync);
    });
    const trainer = root.querySelector('[data-trainer-select]');
    const other = root.querySelector('[data-trainer-other]');
    const erg = root.querySelector('[data-trainer-erg]');
    if (trainer) {
      const syncT = () => {
        if (other) other.hidden = trainer.value !== 'other';
        if (erg) erg.hidden = trainer.value !== 'smart_trainer';
      };
      trainer.addEventListener('change', syncT);
    }
  });

  // Wire conditional fields inside any dynamic row (Steps 3, 5, 6)
  function wireRow(row) {
    const act = row.querySelector('[data-other-act]');
    if (act) {
      const nameBox = row.querySelector('[data-other-name]');
      const legsBox = row.querySelector('[data-other-legs]');
      const sync = () => {
        if (nameBox) nameBox.hidden = act.value !== 'other';
        if (legsBox) legsBox.hidden = !LEG_ACTS.has(act.value);
      };
      act.addEventListener('change', sync);
    }
    const dayCbs = row.querySelectorAll('[data-other-day]');
    const timesBox = row.querySelector('[data-other-times]');
    if (dayCbs.length && timesBox) {
      const syncDays = () => {
        timesBox.hidden = Array.from(dayCbs).some(cb => cb.checked);
      };
      dayCbs.forEach(cb => cb.addEventListener('change', syncDays));
      syncDays();
    }
    const gkind = row.querySelector('[data-goal-kind]');
    if (gkind) {
      const mBox = row.querySelector('[data-goal-metric]');
      const eBox = row.querySelector('[data-goal-event]');
      const sync = () => {
        if (mBox) mBox.hidden = gkind.value !== 'metric';
        if (eBox) eBox.hidden = gkind.value !== 'event';
      };
      gkind.addEventListener('change', sync);
    }
    const etype = row.querySelector('[data-event-type]');
    if (etype) {
      const dBox = row.querySelector('[data-event-days]');
      const sync = () => { if (dBox) dBox.hidden = etype.value !== 'multi_day'; };
      etype.addEventListener('change', sync);
    }
    const area = row.querySelector('[data-inj-area]');
    if (area) {
      const oBox = row.querySelector('[data-inj-other]');
      const sync = () => { if (oBox) oBox.hidden = area.value !== 'other'; };
      area.addEventListener('change', sync);
    }
  }

  // Dynamic repeatable lists (Steps 3, 4, 5, 6)
  document.querySelectorAll('[data-list]').forEach(list => {
    const max = Number(list.dataset.max || 10);
    const rowsBox = list.querySelector('[data-rows]');
    const addBtn = list.querySelector('[data-add-row]');
    const emptyHint = list.querySelector('[data-empty]');
    const tpl = list.querySelector('template[data-row-tpl]');
    let nextIdx = rowsBox ? rowsBox.querySelectorAll('[data-row]').length : 0;

    function syncList() {
      const rows = rowsBox.querySelectorAll('[data-row]');
      if (emptyHint) emptyHint.hidden = rows.length > 0;
      if (addBtn) addBtn.disabled = rows.length >= max;
      if (list.dataset.list === 'goal' && rows.length > 0) {
        const radios = rowsBox.querySelectorAll('input[name="goal_main"]');
        if (!Array.from(radios).some(r => r.checked) && radios[0]) radios[0].checked = true;
      }
    }

    rowsBox.querySelectorAll('[data-row]').forEach(wireRow);
    rowsBox.addEventListener('click', e => {
      const btn = e.target.closest('[data-remove-row]');
      if (!btn) return;
      const row = btn.closest('[data-row]');
      if (row) row.remove();
      syncList();
    });
    if (addBtn && tpl) {
      addBtn.addEventListener('click', () => {
        if (rowsBox.querySelectorAll('[data-row]').length >= max) return;
        const idx = nextIdx++;
        const wrap = document.createElement('div');
        wrap.innerHTML = tpl.innerHTML.replaceAll('__IDX__', String(idx));
        const row = wrap.firstElementChild;
        if (row) {
          rowsBox.appendChild(row);
          wireRow(row);
        }
        syncList();
      });
    }
    syncList();
  });

  // Step 5: Maintenance toggle hides/shows dated goals list
  document.querySelectorAll('[data-goals-wrap]').forEach(wrap => {
    const cb = wrap.querySelector('[data-maintenance-toggle]');
    const list = wrap.querySelector('[data-goals-list]');
    if (cb && list) {
      cb.addEventListener('change', () => { list.hidden = cb.checked; });
    }
  });

  // Step 6: Yes/No injuries toggle
  document.querySelectorAll('[data-injuries-wrap]').forEach(wrap => {
    const list = wrap.querySelector('[data-inj-list]');
    const radios = wrap.querySelectorAll('[data-has-injury]');
    const sync = () => {
      const checked = wrap.querySelector('[data-has-injury]:checked');
      if (list) list.hidden = !checked || checked.value !== 'yes';
    };
    radios.forEach(r => r.addEventListener('change', sync));
  });

  // Step 7: Live per-option explanation under dropdowns + 500-char notes counter
  document.querySelectorAll('[data-desc-select]').forEach(sel => {
    const out = sel.parentElement && sel.parentElement.querySelector('[data-desc-out]');
    if (!out) return;
    const sync = () => {
      const opt = sel.options[sel.selectedIndex];
      out.textContent = (opt && opt.dataset.desc) || '';
    };
    sel.addEventListener('change', sync);
    sync();
  });
  document.querySelectorAll('[data-notes-box]').forEach(box => {
    const count = box.parentElement && box.parentElement.querySelector('[data-char-count]');
    if (!count) return;
    const sync = () => {
      const n = box.value.length;
      count.textContent = `${n} / 500 characters`;
      count.classList.toggle('over', n > 500);
    };
    box.addEventListener('input', sync);
  });

  // Start again confirmation: enable red button only when START is typed
  document.querySelectorAll('[data-start-again]').forEach(form => {
    const inp = form.querySelector('[data-start-input]');
    const btn = form.querySelector('[data-start-btn]');
    if (!inp || !btn) return;
    const sync = () => { btn.disabled = inp.value.trim() !== 'START'; };
    inp.addEventListener('input', sync);
    sync();
  });
})();
