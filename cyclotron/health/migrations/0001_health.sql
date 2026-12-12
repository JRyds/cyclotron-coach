-- health: one typed row per athlete per day from Garmin's morning readings (D3 section 2). A day Garmin has
-- no data for has no row or a blank column: never estimated.
CREATE TABLE health_days (
    athlete_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    resting_hr INTEGER,
    hrv_overnight_ms INTEGER,
    sleep_s INTEGER,
    sleep_start_utc TEXT,
    sleep_end_utc TEXT,
    overnight_hr INTEGER,
    breathing_brpm REAL,
    steps INTEGER,
    sleep_stages_json TEXT CHECK (sleep_stages_json IS NULL OR json_valid(sleep_stages_json)),
    spo2_avg REAL,
    floors_up INTEGER,
    hr_high INTEGER,
    updated_utc TEXT NOT NULL,
    PRIMARY KEY (athlete_id, date)
) STRICT;
