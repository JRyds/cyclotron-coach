-- analysis: per-session bundles and the look-up rows kept from them (D3 section 2 and 6).
CREATE TABLE analysis_bundles (
    activity_id INTEGER NOT NULL,
    athlete_id INTEGER NOT NULL,
    session_no INTEGER NOT NULL,
    local_date TEXT NOT NULL,
    processing_version INTEGER NOT NULL,
    values_used_json TEXT NOT NULL CHECK (json_valid(values_used_json)),
    settings_used_json TEXT NOT NULL CHECK (json_valid(settings_used_json)),
    bundle_json TEXT NOT NULL CHECK (json_valid(bundle_json)),
    waiting_json TEXT NOT NULL CHECK (json_valid(waiting_json)),
    error TEXT,
    computed_utc TEXT NOT NULL,
    PRIMARY KEY (activity_id, session_no)
) STRICT;
CREATE INDEX analysis_bundles_by_date ON analysis_bundles (athlete_id, local_date);

CREATE TABLE analysis_best_efforts (
    activity_id INTEGER NOT NULL,
    athlete_id INTEGER NOT NULL,
    session_no INTEGER NOT NULL,
    local_date TEXT NOT NULL,
    duration_s INTEGER NOT NULL,
    start_s INTEGER NOT NULL,
    watts INTEGER NOT NULL,
    after_kj_per_kg REAL,
    kj_per_kg_above_cp REAL,
    PRIMARY KEY (activity_id, session_no, duration_s)
) STRICT;
CREATE INDEX analysis_best_efforts_by_date ON analysis_best_efforts (athlete_id, duration_s, local_date);

CREATE TABLE analysis_steady_blocks (
    activity_id INTEGER NOT NULL,
    athlete_id INTEGER NOT NULL,
    session_no INTEGER NOT NULL,
    local_date TEXT NOT NULL,
    band TEXT NOT NULL,
    start_s INTEGER NOT NULL,
    duration_s INTEGER NOT NULL,
    avg_power REAL,
    avg_hr REAL,
    watts_per_beat REAL GENERATED ALWAYS AS (avg_power / avg_hr) STORED,
    ef REAL,
    decoupling_pct REAL,
    temperature_c REAL
) STRICT;
CREATE INDEX analysis_steady_blocks_by_date ON analysis_steady_blocks (athlete_id, local_date);

CREATE TABLE analysis_hr_minutes (
    activity_id INTEGER NOT NULL,
    athlete_id INTEGER NOT NULL,
    session_no INTEGER NOT NULL,
    local_date TEXT NOT NULL,
    minute INTEGER NOT NULL,
    hr INTEGER NOT NULL,
    watts INTEGER NOT NULL,
    PRIMARY KEY (activity_id, session_no, minute)
) STRICT;
CREATE INDEX analysis_hr_minutes_by_date ON analysis_hr_minutes (athlete_id, local_date);

CREATE TABLE analysis_cp_from_rides (
    athlete_id INTEGER NOT NULL,
    as_of_date TEXT NOT NULL,
    cp REAL NOT NULL,
    w_prime REAL NOT NULL,
    points_json TEXT NOT NULL CHECK (json_valid(points_json)),
    PRIMARY KEY (athlete_id, as_of_date)
) STRICT;
