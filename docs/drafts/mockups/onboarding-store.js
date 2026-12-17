/* Shared state, constants, and shell helpers for the onboarding mock-up. No server required. */
window.ONB = (() => {
  const DRAFT_KEY = 'cyclotron_onb_draft_v1';
  const SAVED_KEY = 'cyclotron_onb_saved_v1';
  const TAGS_KEY = 'cyclotron_onb_show_tags_v1';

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
  const EVENT_TYPES = ['Sportive or gran fondo', 'Race', 'Multi-day tour', 'Time trial', 'Other'];
  const INJURY_AREAS = ['Knee', 'Hip', 'Lower back', 'Neck or shoulder', 'Hand or wrist', 'Foot or ankle', 'Other'];
  const FTP_METHODS = [
    'A 20-minute test', 'A ramp test', 'Another test', 'From a hard ride or race', 'My own guess'
  ];
  const HR_METHODS = ['A max test', 'Highest seen on a hard ride or race', 'My own guess'];

  const HELP = {
    input_level: 'Reviews only: reviews your rides and answers you, never suggests what to ride. Questions: also asks questions that help you decide. Suggestions: also proposes changes, and you accept or decline each one.',
    detail: 'How much a full note covers: brief, one section; standard, two; full, three.',
    encouragement: 'Praise only, not tone. Measured: records and clear improvements, always with what they rest on. Moderate: also steady, consistent work. Plenty: good sessions often.',
    intensity_mix: 'Pyramidal: mostly easy, some tempo and threshold, a little above. Polarised: mostly easy, the rest hard, little in between. Threshold: a lot of tempo and threshold. Home tracks your rides against it.',
    erg: 'ERG mode means your trainer holds the target power for you. It decides how workout rides are scored.'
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
          { activity: 'Strength or bodyweight', name: '', times: '2', days: ['Tuesday', 'Thursday'], minutes: '45', legs: 'Yes', note: 'Lower-body squats and lunges' },
          { activity: 'Walking', name: '', times: '3', days: ['Monday', 'Wednesday', 'Friday'], minutes: '30', legs: '', note: '' }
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
          { kind: 'An event', measure: '', target: '', event_name: 'Spring Valley Gran Fondo', event_type: 'Sportive or gran fondo', distance: '125', climbing: '1850', text: '', by: '2027-06-20' }
        ]
      },
      step6: {
        has_injury: 'Yes',
        rows: [{ area: 'Knee', area_other: '', status: 'In the past', note: 'Right knee ache on low-cadence steep climbs; keep cadence above 75 rpm' }]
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
      const parsed = JSON.parse(raw);
      return Object.assign(emptyState(), parsed);
    } catch { return fallback(); }
  }

  function loadDraft() { return load(DRAFT_KEY, emptyState); }
  function saveDraft(state) { localStorage.setItem(DRAFT_KEY, JSON.stringify(state)); }
  function loadSaved() { return load(SAVED_KEY, sampleState); }
  function saveSaved(state) { localStorage.setItem(SAVED_KEY, JSON.stringify(state)); }
  function clearForRestart() {
    const cur = loadDraft();
    const fresh = emptyState();
    fresh.step1 = cur.step1;
    saveDraft(fresh);
    const saved = loadSaved();
    const freshSaved = emptyState();
    freshSaved.step1 = saved.step1;
    saveSaved(freshSaved);
  }

  function todayISO() {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
  }

  function daysBetween(a, b) {
    return Math.round((new Date(b + 'T00:00:00') - new Date(a + 'T00:00:00')) / 86400000);
  }

  function esc(str) {
    return String(str ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function ctag(kind, text) {
    const cls = kind === 'New' ? 'new' : kind === 'Changed' ? 'changed' : kind === 'Merged' ? 'merged' : 'same';
    const label = text ? `${kind}: ${text}` : kind;
    return `<span class="ctag ${cls}">${esc(label)}</span>`;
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
        const open = dr.hidden; dr.hidden = !open;
        mb.setAttribute('aria-expanded', String(open));
      });
      document.addEventListener('keydown', e => {
        if (e.key === 'Escape' && !dr.hidden) { dr.hidden = true; mb.setAttribute('aria-expanded', 'false'); mb.focus(); }
      });
    }
    const showTags = localStorage.getItem(TAGS_KEY) !== '0';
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
  }

  function isFromReview() {
    return new URLSearchParams(location.search).get('from') === 'review';
  }

  return {
    DAYS, TIME_ZONES, DAY_TIMES, TRAINERS, OTHER_KINDS, LEG_KINDS, SESSION_MINS,
    AWAY_KINDS, GOAL_KINDS, GOAL_MEASURES, EVENT_TYPES, INJURY_AREAS, FTP_METHODS, HR_METHODS, HELP,
    emptyState, sampleState, loadDraft, saveDraft, loadSaved, saveSaved, clearForRestart,
    todayISO, daysBetween, esc, ctag, showErrors, initShell, isFromReview
  };
})();
