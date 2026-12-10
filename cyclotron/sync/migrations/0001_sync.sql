-- sync: when things ran per athlete (D3 sections 2, 3 and 8).
CREATE TABLE sync_state (
    athlete_id INTEGER PRIMARY KEY,
    health_done_date TEXT,
    last_health_attempt_utc TEXT,
    last_open_sync_utc TEXT,
    history_done INTEGER NOT NULL DEFAULT 0 CHECK (history_done IN (0, 1))
) STRICT;

CREATE TABLE sync_runs (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('activities', 'health', 'history')),
    started_utc TEXT NOT NULL,
    finished_utc TEXT,
    result TEXT CHECK (result IS NULL OR result IN ('ok', 'failed')),
    text TEXT
) STRICT;
CREATE INDEX sync_runs_by_athlete ON sync_runs (athlete_id, started_utc);
