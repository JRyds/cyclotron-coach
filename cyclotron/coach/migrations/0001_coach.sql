-- coach: threads, messages, note versions, the package each call was sent, action cards and calls (D3 section 2).
CREATE TABLE coach_threads (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('activity', 'general', 'onboarding', 'weekly', 'flag', 'break')),
    activity_id INTEGER,
    flag_id INTEGER,
    break_start_date TEXT,
    created_utc TEXT NOT NULL,
    seen_utc TEXT
) STRICT;
CREATE UNIQUE INDEX coach_threads_one_per_activity ON coach_threads (activity_id) WHERE kind = 'activity';
CREATE INDEX coach_threads_by_athlete ON coach_threads (athlete_id, kind);

CREATE TABLE coach_packages (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    sections_json TEXT NOT NULL,
    rendered_text TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    built_utc TEXT NOT NULL
) STRICT;
CREATE INDEX coach_packages_by_hash ON coach_packages (athlete_id, sha256);

CREATE TABLE coach_calls (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    model TEXT NOT NULL,
    effort TEXT NOT NULL,
    input_tokens INTEGER,
    cache_read_tokens INTEGER,
    cache_write_tokens INTEGER,
    output_tokens INTEGER,
    stop_reason TEXT,
    error TEXT,
    started_utc TEXT NOT NULL,
    duration_ms INTEGER
) STRICT;

CREATE TABLE coach_messages (
    id INTEGER PRIMARY KEY,
    thread_id INTEGER NOT NULL REFERENCES coach_threads (id),
    athlete_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('coach', 'athlete')),
    kind TEXT NOT NULL CHECK (kind IN ('question', 'answer', 'note', 'reply', 'chat')),
    note_version INTEGER,
    stale INTEGER NOT NULL DEFAULT 0 CHECK (stale IN (0, 1)),
    sources_json TEXT,
    text TEXT NOT NULL,
    body_json TEXT,
    package_id INTEGER REFERENCES coach_packages (id),
    call_id INTEGER REFERENCES coach_calls (id),
    created_utc TEXT NOT NULL
) STRICT;
CREATE INDEX coach_messages_by_thread ON coach_messages (thread_id, id);

CREATE TABLE coach_actions (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL REFERENCES coach_messages (id),
    kind TEXT NOT NULL CHECK (kind IN ('coach_profile', 'test', 'intensity_mix', 'break')),
    proposal_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'accepted', 'declined')),
    decided_utc TEXT
) STRICT;
CREATE INDEX coach_actions_by_athlete ON coach_actions (athlete_id, status);
