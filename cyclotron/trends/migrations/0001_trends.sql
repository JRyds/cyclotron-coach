-- trends: daily figures per athlete and training breaks (D3 section 2).
CREATE TABLE trends_daily (
    athlete_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    trimp REAL,
    session_rpe REAL,
    load_7d REAL NOT NULL,
    usual_load REAL,
    fitness REAL,
    fatigue REAL,
    form REAL,
    settling INTEGER NOT NULL CHECK (settling IN (0, 1)),
    resting_hr_7d REAL,
    hrv_7d REAL,
    sleep_7d REAL,
    overnight_hr_7d REAL,
    breathing_7d REAL,
    steps_7d REAL,
    readings_json TEXT NOT NULL CHECK (json_valid(readings_json)),
    markers_json TEXT NOT NULL CHECK (json_valid(markers_json)),
    set_hr INTEGER,
    watts_at_set_hr INTEGER,
    ef_6 REAL,
    fitness_line REAL,
    fitness_colour TEXT CHECK (fitness_colour IS NULL OR fitness_colour IN ('grey', 'green', 'red')),
    estimated_ftp_json TEXT CHECK (estimated_ftp_json IS NULL OR json_valid(estimated_ftp_json)),
    intensity_json TEXT NOT NULL CHECK (json_valid(intensity_json)),
    built_utc TEXT NOT NULL,
    PRIMARY KEY (athlete_id, date)
) STRICT;

CREATE TABLE trends_breaks (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    found_by TEXT NOT NULL CHECK (found_by IN ('cyclotron', 'athlete')),
    kind TEXT CHECK (kind IS NULL OR kind IN ('easy_week', 'training_break', 'illness', 'other')),
    notes TEXT,
    answered_utc TEXT,
    created_utc TEXT NOT NULL,
    UNIQUE (athlete_id, start_date)
) STRICT;
