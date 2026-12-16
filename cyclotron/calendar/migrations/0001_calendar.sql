-- calendar: workouts, versions, steps, targets, planned sessions, ride matches, notes, and plan changes (M2).
-- Every table carries athlete_id NOT NULL and is STRICT. No cross-module REFERENCES.

-- 1. Workouts: library entries. Metadata lives on versions so past sessions keep their planned name and intent.
CREATE TABLE calendar_workouts (
    id          INTEGER PRIMARY KEY,
    athlete_id  INTEGER NOT NULL,
    created_utc TEXT NOT NULL CHECK (created_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', created_utc)),
    deleted_utc TEXT CHECK (deleted_utc IS NULL OR deleted_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', deleted_utc)),
    CHECK (deleted_utc IS NULL OR deleted_utc >= created_utc)
) STRICT;
CREATE INDEX calendar_workouts_athlete ON calendar_workouts (athlete_id, deleted_utc);

-- 2. Workout versions: immutable once written.
CREATE TABLE calendar_workout_versions (
    id          INTEGER PRIMARY KEY,
    athlete_id  INTEGER NOT NULL,
    workout_id  INTEGER NOT NULL REFERENCES calendar_workouts (id) ON DELETE CASCADE,
    version_no  INTEGER NOT NULL CHECK (version_no >= 1),
    name        TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80),
    notes       TEXT NOT NULL DEFAULT '' CHECK (length(notes) <= 512),
    intent      TEXT,
    source      TEXT NOT NULL CHECK (source IN ('athlete', 'coach')),
    created_utc TEXT NOT NULL CHECK (created_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', created_utc)),
    UNIQUE (workout_id, version_no)
) STRICT;
CREATE INDEX calendar_workout_versions_workout ON calendar_workout_versions (athlete_id, workout_id);

CREATE TRIGGER calendar_workout_versions_kept BEFORE UPDATE ON calendar_workout_versions
BEGIN SELECT RAISE(ABORT, 'workout versions are never changed'); END;

-- 3. Steps of a version, in Garmin's order (a repeat row follows the steps it repeats).
CREATE TABLE calendar_workout_steps (
    athlete_id         INTEGER NOT NULL,
    workout_version_id INTEGER NOT NULL REFERENCES calendar_workout_versions (id) ON DELETE CASCADE,
    step_no            INTEGER NOT NULL CHECK (step_no >= 0),
    step_type          TEXT NOT NULL
                       CHECK (step_type IN ('warmup', 'active', 'recover', 'rest', 'cooldown', 'other', 'repeat')),
    duration_kind      TEXT CHECK (duration_kind IS NULL OR duration_kind IN (
                           'time', 'lap_press', 'distance', 'calories',
                           'hr_below', 'hr_above', 'power_below', 'power_above')),
    duration_s         INTEGER CHECK (duration_s IS NULL OR duration_s BETWEEN 1 AND 86399),
    duration_m         INTEGER CHECK (duration_m IS NULL OR duration_m BETWEEN 1 AND 42949672),
    duration_kcal      INTEGER CHECK (duration_kcal IS NULL OR duration_kcal BETWEEN 1 AND 4294967295),
    duration_pct       INTEGER CHECK (duration_pct IS NULL OR duration_pct BETWEEN 30 AND 300),
    repeat_from_step   INTEGER,
    repeat_count       INTEGER CHECK (repeat_count IS NULL OR repeat_count BETWEEN 2 AND 99),
    skip_last_recover  INTEGER CHECK (skip_last_recover IS NULL OR skip_last_recover IN (0, 1)),
    note               TEXT NOT NULL DEFAULT '' CHECK (length(note) <= 200),
    PRIMARY KEY (workout_version_id, step_no),
    CHECK ((step_type = 'repeat') = (duration_kind IS NULL)),
    CHECK ((step_type = 'repeat') = (repeat_from_step IS NOT NULL)),
    CHECK ((step_type = 'repeat') = (repeat_count IS NOT NULL)),
    CHECK ((step_type = 'repeat') = (skip_last_recover IS NOT NULL)),
    CHECK (repeat_from_step IS NULL OR repeat_from_step BETWEEN 0 AND step_no - 1),
    CHECK (step_type <> 'repeat' OR note = ''),
    CHECK ((duration_kind = 'time') = (duration_s IS NOT NULL)),
    CHECK ((duration_kind = 'distance') = (duration_m IS NOT NULL)),
    CHECK ((duration_kind = 'calories') = (duration_kcal IS NOT NULL)),
    CHECK ((duration_kind IN ('hr_below', 'hr_above', 'power_below', 'power_above')) = (duration_pct IS NOT NULL)),
    CHECK (duration_kind NOT IN ('hr_below', 'hr_above') OR duration_pct BETWEEN 50 AND 100)
) STRICT;

CREATE TRIGGER calendar_workout_steps_kept BEFORE UPDATE ON calendar_workout_steps
BEGIN SELECT RAISE(ABORT, 'workout steps are never changed'); END;

-- 4. Step targets: primary and optional secondary. No row means No Target.
CREATE TABLE calendar_workout_targets (
    athlete_id         INTEGER NOT NULL,
    workout_version_id INTEGER NOT NULL,
    step_no            INTEGER NOT NULL,
    slot               TEXT NOT NULL CHECK (slot IN ('primary', 'secondary')),
    kind               TEXT NOT NULL
                       CHECK (kind IN ('power_zone', 'hr_zone', 'power_pct_ftp', 'hr_pct_max', 'cadence', 'speed')),
    zone               INTEGER CHECK (zone IS NULL OR zone BETWEEN 1 AND 7),
    low_pct            INTEGER CHECK (low_pct IS NULL OR low_pct BETWEEN 30 AND 300),
    high_pct           INTEGER CHECK (high_pct IS NULL OR high_pct BETWEEN 30 AND 300),
    low_rpm            INTEGER CHECK (low_rpm IS NULL OR low_rpm BETWEEN 1 AND 255),
    high_rpm           INTEGER CHECK (high_rpm IS NULL OR high_rpm BETWEEN 1 AND 255),
    low_kmh            REAL CHECK (low_kmh IS NULL OR low_kmh > 0),
    high_kmh           REAL CHECK (high_kmh IS NULL OR high_kmh > 0),
    PRIMARY KEY (workout_version_id, step_no, slot),
    FOREIGN KEY (workout_version_id, step_no) REFERENCES calendar_workout_steps (workout_version_id, step_no) ON DELETE CASCADE,
    CHECK ((kind IN ('power_zone', 'hr_zone')) = (zone IS NOT NULL)),
    CHECK (kind <> 'hr_zone' OR zone <= 5),
    CHECK ((kind IN ('power_pct_ftp', 'hr_pct_max')) = (low_pct IS NOT NULL)),
    CHECK ((low_pct IS NULL) = (high_pct IS NULL) AND (low_pct IS NULL OR low_pct <= high_pct)),
    CHECK (kind <> 'hr_pct_max' OR (low_pct >= 50 AND high_pct <= 100)),
    CHECK ((kind = 'cadence') = (low_rpm IS NOT NULL)),
    CHECK ((low_rpm IS NULL) = (high_rpm IS NULL) AND (low_rpm IS NULL OR low_rpm <= high_rpm)),
    CHECK ((kind = 'speed') = (low_kmh IS NOT NULL)),
    CHECK ((low_kmh IS NULL) = (high_kmh IS NULL) AND (low_kmh IS NULL OR low_kmh <= high_kmh))
) STRICT;

CREATE TRIGGER calendar_workout_targets_allowed BEFORE INSERT ON calendar_workout_targets
BEGIN
    SELECT RAISE(ABORT, 'a repeat step takes no target')
    WHERE (SELECT step_type FROM calendar_workout_steps
           WHERE workout_version_id = NEW.workout_version_id AND step_no = NEW.step_no) = 'repeat';
    SELECT RAISE(ABORT, 'a rest step takes no target')
    WHERE (SELECT step_type FROM calendar_workout_steps
           WHERE workout_version_id = NEW.workout_version_id AND step_no = NEW.step_no) = 'rest';
    SELECT RAISE(ABORT, 'a secondary target needs a primary target')
    WHERE NEW.slot = 'secondary' AND NOT EXISTS (
        SELECT 1 FROM calendar_workout_targets
        WHERE workout_version_id = NEW.workout_version_id AND step_no = NEW.step_no AND slot = 'primary');
END;

CREATE TRIGGER calendar_workout_targets_kept BEFORE UPDATE ON calendar_workout_targets
BEGIN SELECT RAISE(ABORT, 'workout step targets are never changed'); END;

-- 5. Planned sessions: a workout version on a day. Replacement rows keep full history.
CREATE TABLE calendar_sessions (
    id                 INTEGER PRIMARY KEY,
    athlete_id         INTEGER NOT NULL,
    local_date         TEXT NOT NULL CHECK (local_date IS date(local_date)),
    workout_version_id INTEGER NOT NULL REFERENCES calendar_workout_versions (id),
    source             TEXT NOT NULL CHECK (source IN ('athlete', 'coach')),
    replaces_id        INTEGER UNIQUE REFERENCES calendar_sessions (id),
    created_utc        TEXT NOT NULL CHECK (created_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', created_utc)),
    replaced_utc       TEXT CHECK (replaced_utc IS NULL OR replaced_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', replaced_utc)),
    CHECK (replaced_utc IS NULL OR replaced_utc >= created_utc)
) STRICT;
CREATE INDEX calendar_sessions_current ON calendar_sessions (athlete_id, local_date) WHERE replaced_utc IS NULL;
CREATE INDEX calendar_sessions_version ON calendar_sessions (workout_version_id);

CREATE TRIGGER calendar_sessions_same_athlete BEFORE INSERT ON calendar_sessions
BEGIN
    SELECT RAISE(ABORT, 'a session needs a workout of the same athlete')
    WHERE (SELECT athlete_id FROM calendar_workout_versions WHERE id = NEW.workout_version_id) IS NOT NEW.athlete_id;
    SELECT RAISE(ABORT, 'a session replaces only the same athlete''s session')
    WHERE NEW.replaces_id IS NOT NULL
      AND (SELECT athlete_id FROM calendar_sessions WHERE id = NEW.replaces_id) IS NOT NEW.athlete_id;
END;

-- 6. Ride matches: strictly 1-to-1 between a session and a cycling activity. Deleted on Unmatch.
CREATE TABLE calendar_matches (
    session_id  INTEGER PRIMARY KEY REFERENCES calendar_sessions (id) ON DELETE CASCADE,
    athlete_id  INTEGER NOT NULL,
    activity_id INTEGER NOT NULL UNIQUE,
    matched_by  TEXT NOT NULL CHECK (matched_by IN ('name', 'hand')),
    matched_utc TEXT NOT NULL CHECK (matched_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', matched_utc))
) STRICT;
CREATE INDEX calendar_matches_athlete ON calendar_matches (athlete_id);

CREATE TRIGGER calendar_matches_same_athlete BEFORE INSERT ON calendar_matches
BEGIN
    SELECT RAISE(ABORT, 'a match needs a session of the same athlete')
    WHERE (SELECT athlete_id FROM calendar_sessions WHERE id = NEW.session_id) IS NOT NEW.athlete_id;
END;

-- 7. Calendar notes: dated local reminders, versioned via replacement rows.
CREATE TABLE calendar_notes (
    id           INTEGER PRIMARY KEY,
    athlete_id   INTEGER NOT NULL,
    local_date   TEXT NOT NULL CHECK (local_date IS date(local_date)),
    title        TEXT NOT NULL CHECK (length(trim(title)) >= 1),
    note         TEXT NOT NULL DEFAULT '',
    replaces_id  INTEGER UNIQUE REFERENCES calendar_notes (id),
    created_utc  TEXT NOT NULL CHECK (created_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', created_utc)),
    replaced_utc TEXT CHECK (replaced_utc IS NULL OR replaced_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', replaced_utc)),
    CHECK (replaced_utc IS NULL OR replaced_utc >= created_utc)
) STRICT;
CREATE INDEX calendar_notes_current ON calendar_notes (athlete_id, local_date) WHERE replaced_utc IS NULL;

CREATE TRIGGER calendar_notes_kept BEFORE UPDATE ON calendar_notes
WHEN NEW.id IS NOT OLD.id OR NEW.athlete_id IS NOT OLD.athlete_id OR NEW.local_date IS NOT OLD.local_date
     OR NEW.title IS NOT OLD.title OR NEW.note IS NOT OLD.note OR NEW.replaces_id IS NOT OLD.replaces_id
     OR NEW.created_utc IS NOT OLD.created_utc OR OLD.replaced_utc IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'calendar notes are never changed; write a new row'); END;

-- 8. Plan change log: what changed, by whom, and from where (read by Milestone 4 dispatch and Milestone 3 coach).
CREATE TABLE calendar_changes (
    id              INTEGER PRIMARY KEY,
    athlete_id      INTEGER NOT NULL,
    session_id      INTEGER NOT NULL REFERENCES calendar_sessions (id),
    change          TEXT NOT NULL CHECK (change IN ('added', 'moved', 'changed', 'removed')),
    source          TEXT NOT NULL CHECK (source IN ('athlete', 'coach')),
    via             TEXT NOT NULL CHECK (via IN ('calendar', 'workout', 'delete', 'coach_card')),
    coach_action_id INTEGER,
    from_date       TEXT CHECK (from_date IS NULL OR from_date IS date(from_date)),
    to_date         TEXT CHECK (to_date IS NULL OR to_date IS date(to_date)),
    from_version_id INTEGER,
    to_version_id   INTEGER,
    created_utc     TEXT NOT NULL CHECK (created_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', created_utc))
) STRICT;
CREATE INDEX calendar_changes_athlete ON calendar_changes (athlete_id, id);
