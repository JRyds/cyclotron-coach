-- garmin: the Personal API key, every activity download with its status, and raw health responses (D3 section 2).
CREATE TABLE garmin_links (
    athlete_id INTEGER PRIMARY KEY,
    key_encrypted TEXT,
    key_expires_date TEXT,
    added_utc TEXT NOT NULL,
    last_ok_utc TEXT,
    last_error TEXT
) STRICT;

CREATE TABLE garmin_activity_files (
    athlete_id INTEGER NOT NULL,
    garmin_activity_id TEXT NOT NULL,
    summary_json TEXT NOT NULL CHECK (json_valid(summary_json)),
    start_utc TEXT,
    status TEXT NOT NULL CHECK (status IN ('pending', 'done', 'failed')),
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    fit_path TEXT,
    fetched_utc TEXT,
    PRIMARY KEY (athlete_id, garmin_activity_id)
) STRICT;

CREATE TABLE garmin_health_raw (
    athlete_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    calendar_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('found', 'empty', 'failed')),
    data_json TEXT CHECK (data_json IS NULL OR json_valid(data_json)),
    attempts INTEGER NOT NULL DEFAULT 0,
    fetched_utc TEXT NOT NULL,
    PRIMARY KEY (athlete_id, kind, calendar_date)
) STRICT;
