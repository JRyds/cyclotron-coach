/* Shared state, constants, per-option descriptions, and shell helpers. No server required. */
window.ONB = (() => {
  const DRAFT_KEY = 'cyclotron_onb_draft_v2';
  const SAVED_KEY = 'cyclotron_onb_saved_v2';
  const TAGS_KEY = 'cyclotron_onb_show_tags_v2';

  const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  const TIME_ZONES = ['Europe/Berlin', 'Europe/Madrid', 'Europe/London', 'Europe/Paris', 'Europe/Stockholm', 'UTC'];
  const DAY_TIMES = ['30 min', '45 min', '1 h', '1 h 30', '2 h', '3 h', '4 h or more'];
  const TRAINERS = ['Smart trainer', 'Rollers', 'Basic trainer', 'No indoor riding', 'Other'];
  const OTHER_KINDS = [
    'Strength or bodyweight', 'Walking', 'Hiking', 'Running', 'Swimming', 'Yoga or mobility', 'Other'
  ];
  const LEG_KINDS = ['Strength or bodyweight', 'Running', 'Hiking'];
  const SESSION_MINS = ['15', '20', '30', '45', '60', '90', '120'];
  const AWAY_KINDS = ['Holiday or travel', 'Busy with work or family', 'Other'];
  const GOAL_KINDS = ['A figure', 'An event', 'Something else'];
  const GOAL_MEASURES = [
    'FTP', 'Best 5-minute power', 'Best 20-minute power', 'Watts at the middle of Power Z2', 'Weight'
  ];
  const EVENT_TYPES = ['Sportive or gran fondo', 'Brevet', 'Race', 'Multi-day tour', 'Time trial', 'Other'];
  const INJURY_AREAS = ['Knee', 'Hip', 'Lower back', 'Neck or shoulder', 'Hand or wrist', 'Foot or ankle', 'Other'];
  const FTP_METHODS = [
    'A 20-minute test', 'A ramp test', 'Another test', 'From a hard ride or race', 'My own guess'
  ];
  const HR_METHODS = ['A max test', 'Highest seen on a hard ride or race', 'My own guess'];

  const OPT_DESC = {
    ftp_method: {
      'A 20-minute test': '95% of your best steady 20-minute effort — treated as a reliable test.',
      'A ramp test': 'Step test to exhaustion — treated as a test, though it can read slightly high for some riders.',
      'Another test': 'Any structured field or lab test (e.g. 8-minute or critical power test).',
      'From a hard ride or race': 'Estimated from a maximal effort during a ride or race rather than a dedicated test.',
      'My own guess': 'A rough starting point — the coach will flag when your rides suggest a different figure.'
    },
    max_hr_method: {
      'A max test': 'Measured in a dedicated maximal effort or lab test.',
      'Highest seen on a hard ride or race': 'Peak heart rate recorded on a maximal climb, sprint, or race finish.',
      'My own guess': 'A rough estimate — update it in Settings once you see a higher reading on a hard ride.'
    },
    trainer: {
      'Smart trainer': 'Direct-drive or wheel-on trainer that can control resistance automatically.',
      'Rollers': 'Free rollers with manual gearing and cadence control.',
      'Basic trainer': 'Fluid or magnetic trainer where you control effort with your gears.',
      'No indoor riding': 'All planned sessions will be built for riding outdoors.',
      'Other': 'Tell us which indoor setup you use.'
    },
    erg: {
      'Yes': 'Your trainer holds the target watts automatically, so workouts can include short intervals.',
      'No': 'You hold power by gearing, so every timed workout step is kept to at least 3 minutes.'
    },
    legs: {
      'Yes': 'Leaves your legs fatigued — the coach avoids scheduling hard intervals the next day.',
      'A little': 'Mild leg fatigue — the coach keeps it in mind when placing back-to-back hard rides.',
      'No': 'Upper body or low impact — does not restrict hard riding the following day.'
    },
    away_kind: {
      'Holiday or travel': 'Completely off the bike — the coach leaves these days blank.',
      'Busy with work or family': 'No structured training planned while your schedule is full.',
      'Other': 'Any other planned spell where you cannot ride.'
    },
    goal_kind: {
      'A figure': 'Track a specific power or weight target with a target line on your Progress charts.',
      'An event': 'Plan training back from the event date and taper in the final two weeks.',
      'Something else': 'A specific riding goal in your own words with a target date.'
    },
    event_type: {
      'Sportive or gran fondo': 'Long mass-start ride focused on steady endurance and sustained climbs.',
      'Brevet': 'Long-distance randonneuring event (200 km+) built around all-day endurance and pacing.',
      'Race': 'Competitive event with surges, threshold efforts, and repeated hard attacks.',
      'Multi-day tour': 'Back-to-back long days requiring durability and day-to-day recovery.',
      'Time trial': 'Sustained solo effort near threshold power.',
      'Other': 'Any other dated cycling event.'
    },
    input_level: {
      'Reviews only': 'Reviews your rides and answers questions, without proposing plan or profile changes.',
      'Questions': 'Reviews your rides and asks focused questions to help you decide what to do next.',
      'Suggestions': 'Reviews your rides and proposes concrete plan or setting changes you can accept or decline.'
    },
    detail: {
      'Brief': 'Short, punchy ride notes — one concise section.',
      'Standard': 'Balanced ride notes covering the key takeaway and supporting numbers (two sections).',
      'Full': 'In-depth ride breakdown across three sections.'
    },
    encouragement: {
      'Measured': 'Highlights genuine records and clear fitness gains backed by your numbers.',
      'Moderate': 'Also acknowledges steady, consistent training weeks.',
      'Plenty': 'Frequent positive reinforcement for showing up and completing good sessions.'
    },
    intensity_mix: {
      'Pyramidal': 'Mostly easy Zone 2, a moderate amount of tempo/threshold, and a little high intensity.',
      'Polarised': 'Mostly easy Zone 2, the rest hard above threshold, and very little in the middle.',
      'Threshold': 'A higher share of tempo and sweet-spot/threshold work.',
      'Not sure': 'Let the coach pick a sensible default (usually pyramidal) based on your riding.'
    }
  };

  function emptyState() {
    return {
      step1: {
        name: '', time_zone: 'Europe/Berlin', sex: '', birth_date: '', weight: '',
        ftp: '', ftp_method: '', max_hr: '', max_hr_method: '',
        power_meter: false, chest_strap: false, garmin_key: '', key_expires: ''
      },
      step2: { days: {}, trainer: '', trainer_other: '', erg: '' },
      step3: { rows: [] },
      step4: { rows: [] },
      step5: { no_goal: false, goals: [], main_index: 0 },
      step6: { has_injury: '', rows: [] },
      step7: {
        input_level: 'Suggestions', detail: 'Standard', encouragement: 'Measured',
        intensity_mix: 'Not sure', notes: ''
      }
    };
  }

  function sampleState() {
    return {
      step1: {
        name: 'Alex Mercer', time_zone: 'Europe/Berlin', sex: 'Male', birth_date: '1984-05-14',
        weight: '74.5', ftp: '240', ftp_method: 'A 20-minute test', max_hr: '186',
        max_hr_method: 'Highest seen on a hard ride or race', power_meter: true, chest_strap: true,
        garmin_key: 'demo-key-placeholder', key_expires: '2027-12-01'
      },
      step2: {
        days: { Monday: '1 h', Wednesday: '1 h', Saturday: '3 h', Sunday: '1 h 30' },
        trainer: 'Smart trainer', trainer_other: '', erg: 'Yes'
      },
      step3: {
        rows: [
          { activity: 'Strength or bodyweight', name: '', times: '2', days: ['Tuesday', 'Thursday'], minutes: '45', legs: 'Yes' },
          { activity: 'Walking', name: '', times: '3', days: ['Monday', 'Wednesday', 'Friday'], minutes: '30', legs: '' }
        ]
      },
      step4: {
        rows: [{ from: '2027-04-10', to: '2027-04-17', kind: 'Holiday or travel' }]
      },
      step5: {
        no_goal: false,
        main_index: 1,
        goals: [
          { kind: 'A figure', measure: 'FTP', target: '255', event_name: '', event_type: 'Sportive or gran fondo', distance: '', climbing: '', text: '', by: '2027-06-01' },
          { kind: 'An event', measure: '', target: '', event_name: 'Spring 200 km Brevet', event_type: 'Brevet', distance: '205', climbing: '2400', text: '', by: '2027-06-20' }
        ]
      },
      step6: {
        has_injury: 'Yes',
        rows: [{ area: 'Knee', area_other: '', note: 'Right knee aches on low-cadence steep climbs; keep cadence above 75 rpm' }]
      },
      step7: {
        input_level: 'Suggestions', detail: 'Standard', encouragement: 'Measured',
        intensity_mix: 'Pyramidal', notes: 'Indoor rides on weekdays before work; prefer outdoor endurance rides on Saturday.'
      }
    };
  }

  function load(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return fallback();
      return Object.assign(emptyState(), JSON.parse(raw));
    } catch { return fallback(); }
  }

  const loadDraft = () => load(DRAFT_KEY, emptyState);
  const saveDraft = s => localStorage.setItem(DRAFT_KEY, JSON.stringify(s));
  const loadSaved = () => load(SAVED_KEY, sampleState);
  const saveSaved = s => localStorage.setItem(SAVED_KEY, JSON.stringify(s));

  function clearForRestart() {
    const keep1 = loadDraft().step1, fresh = emptyState();
    fresh.step1 = keep1; saveDraft(fresh);
    const keepS = loadSaved().step1, freshS = emptyState();
    freshS.step1 = keepS; saveSaved(freshS);
  }

  function todayISO() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }

  const daysBetween = (a, b) => Math.round((new Date(b + 'T00:00:00') - new Date(a + 'T00:00:00')) / 86400000);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const descFor = (group, val) => (OPT_DESC[group] && val && OPT_DESC[group][val]) ? OPT_DESC[group][val] : '';

  function ctag(kind, text) {
    const cls = kind === 'New' ? 'new' : kind === 'Changed' ? 'changed' : kind === 'Merged' ? 'merged' : 'same';
    return `<span class="ctag ${cls}">${esc(text ? `${kind}: ${text}` : kind)}</span>`;
  }

  function bindDatePickers(root) {
    (root || document).querySelectorAll('input[type="date"]').forEach(el => {
      if (el.dataset.pickerBound) return;
      el.dataset.pickerBound = '1';
      el.addEventListener('click', () => { try { if (el.showPicker) el.showPicker(); } catch {} });
    });
  }

  function showErrors(boxId, errors) {
    const box = document.getElementById(boxId);
    if (!box) return;
    if (!errors.length) { box.innerHTML = ''; box.hidden = true; return; }
    box.innerHTML = errors.map(e => `<div class="panel error">${esc(e)}</div>`).join('');
    box.hidden = false;
    box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function initShell() {
    const mb = document.getElementById('menu-btn'), dr = document.getElementById('drawer');
    if (mb && dr) {
      mb.addEventListener('click', () => {
        const open = dr.hidden; dr.hidden = !open; mb.setAttribute('aria-expanded', String(open));
      });
      document.addEventListener('keydown', e => {
        if (e.key === 'Escape' && !dr.hidden) { dr.hidden = true; mb.setAttribute('aria-expanded', 'false'); mb.focus(); }
      });
    }
    const showTags = localStorage.getItem(TAGS_KEY) === '1';
    document.body.classList.toggle('hide-tags', !showTags);
    const toggle = document.getElementById('toggle-tags');
    if (toggle) {
      toggle.checked = showTags;
      toggle.addEventListener('change', () => {
        document.body.classList.toggle('hide-tags', !toggle.checked);
        localStorage.setItem(TAGS_KEY, toggle.checked ? '1' : '0');
      });
    }
    const fillBtn = document.getElementById('btn-fill-sample');
    if (fillBtn) fillBtn.addEventListener('click', () => { saveDraft(sampleState()); location.reload(); });
    const clearBtn = document.getElementById('btn-clear-draft');
    if (clearBtn) clearBtn.addEventListener('click', () => { saveDraft(emptyState()); location.reload(); });
    bindDatePickers(document);
  }

  const isFromReview = () => new URLSearchParams(location.search).get('from') === 'review';

  return {
    DAYS, TIME_ZONES, DAY_TIMES, TRAINERS, OTHER_KINDS, LEG_KINDS, SESSION_MINS,
    AWAY_KINDS, GOAL_KINDS, GOAL_MEASURES, EVENT_TYPES, INJURY_AREAS, FTP_METHODS, HR_METHODS,
    OPT_DESC, descFor, emptyState, sampleState, loadDraft, saveDraft, loadSaved, saveSaved,
    clearForRestart, todayISO, daysBetween, esc, ctag, bindDatePickers, showErrors, initShell, isFromReview
  };
})();
