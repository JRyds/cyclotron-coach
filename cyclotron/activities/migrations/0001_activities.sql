-- activities: activity records, the stored FIT parts, 1-second streams, and what the athlete sets (D3 section 2).
CREATE TABLE activities_items (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    garmin_activity_id TEXT NOT NULL,
    fit_path TEXT NOT NULL,
    fit_reader_version INTEGER NOT NULL,
    sport TEXT NOT NULL,
    sub_sport TEXT,
    indoor INTEGER CHECK (indoor IS NULL OR indoor IN (0, 1)),
    name TEXT,
    workout_name TEXT,
    start_utc TEXT NOT NULL,
    start_local TEXT NOT NULL,
    local_date TEXT NOT NULL,
    timer_s REAL,
    elapsed_s REAL,
    moving_s REAL,
    distance_m REAL,
    ascent_m REAL,
    descent_m REAL,
    food_kcal REAL,
    drink_ml REAL,
    sessions INTEGER NOT NULL,
    hidden INTEGER NOT NULL DEFAULT 0 CHECK (hidden IN (0, 1)),
    added_utc TEXT NOT NULL,
    UNIQUE (athlete_id, garmin_activity_id)
) STRICT;
CREATE INDEX activities_items_by_date ON activities_items (athlete_id, local_date);

CREATE TABLE activities_parts (
    activity_id INTEGER NOT NULL REFERENCES activities_items (id) ON DELETE CASCADE,
    athlete_id INTEGER NOT NULL,
    session_no INTEGER NOT NULL,
    sport TEXT,
    sub_sport TEXT,
    session_json TEXT NOT NULL CHECK (json_valid(session_json)),
    laps_json TEXT NOT NULL CHECK (json_valid(laps_json)),
    events_json TEXT NOT NULL CHECK (json_valid(events_json)),
    workout_steps_json TEXT NOT NULL CHECK (json_valid(workout_steps_json)),
    climbpro_json TEXT NOT NULL CHECK (json_valid(climbpro_json)),
    device_json TEXT NOT NULL CHECK (json_valid(device_json)),
    zones_target_json TEXT NOT NULL CHECK (json_valid(zones_target_json)),
    time_in_zone_json TEXT NOT NULL CHECK (json_valid(time_in_zone_json)),
    sets_json TEXT NOT NULL CHECK (json_valid(sets_json)),
    has_workout INTEGER NOT NULL CHECK (has_workout IN (0, 1)),
    decode_notes_json TEXT NOT NULL CHECK (json_valid(decode_notes_json)),
    PRIMARY KEY (activity_id, session_no)
) STRICT;

CREATE TABLE activities_streams (
    activity_id INTEGER NOT NULL REFERENCES activities_items (id) ON DELETE CASCADE,
    athlete_id INTEGER NOT NULL,
    session_no INTEGER NOT NULL,
    columns_json TEXT NOT NULL CHECK (json_valid(columns_json)),
    data BLOB NOT NULL,
    PRIMARY KEY (activity_id, session_no)
) STRICT;

CREATE TABLE activities_input (
    activity_id INTEGER PRIMARY KEY REFERENCES activities_items (id) ON DELETE CASCADE,
    athlete_id INTEGER NOT NULL,
    label TEXT,
    notes TEXT,
    rpe INTEGER CHECK (rpe IS NULL OR rpe BETWEEN 1 AND 10),
    rpe_source TEXT CHECK (rpe_source IS NULL OR rpe_source IN ('device', 'typed')),
    feel INTEGER CHECK (feel IS NULL OR feel IN (0, 25, 50, 75, 100)),
    feel_source TEXT CHECK (feel_source IS NULL OR feel_source IN ('device', 'typed')),
    off_day INTEGER NOT NULL DEFAULT 0 CHECK (off_day IN (0, 1)),
    updated_utc TEXT NOT NULL
) STRICT;

CREATE TABLE activities_keep_label (
    activity_id INTEGER PRIMARY KEY REFERENCES activities_items (id) ON DELETE CASCADE,
    athlete_id INTEGER NOT NULL,
    label TEXT NOT NULL
) STRICT;
