-- coach: add 'plan' thread/action kind and 'superseded' action status (M3 slice 2).
-- The migration runner disables foreign_keys for each step and runs PRAGMA foreign_key_check before commit.

CREATE TABLE coach_threads_new (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('activity', 'general', 'onboarding', 'weekly', 'flag', 'break', 'plan')),
    activity_id INTEGER,
    flag_id INTEGER,
    break_start_date TEXT,
    created_utc TEXT NOT NULL,
    seen_utc TEXT
) STRICT;

INSERT INTO coach_threads_new (id, athlete_id, kind, activity_id, flag_id, break_start_date, created_utc, seen_utc)
SELECT id, athlete_id, kind, activity_id, flag_id, break_start_date, created_utc, seen_utc
FROM coach_threads;

DROP TABLE coach_threads;
ALTER TABLE coach_threads_new RENAME TO coach_threads;

CREATE UNIQUE INDEX coach_threads_one_per_activity ON coach_threads (activity_id) WHERE kind = 'activity';
CREATE INDEX coach_threads_by_athlete ON coach_threads (athlete_id, kind);

CREATE TABLE coach_actions_new (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL REFERENCES coach_messages (id),
    kind TEXT NOT NULL CHECK (kind IN ('coach_profile', 'test', 'intensity_mix', 'break', 'plan')),
    proposal_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'accepted', 'declined', 'superseded')),
    decided_utc TEXT
) STRICT;

INSERT INTO coach_actions_new (id, athlete_id, message_id, kind, proposal_json, status, decided_utc)
SELECT id, athlete_id, message_id, kind, proposal_json, status, decided_utc
FROM coach_actions;

DROP TABLE coach_actions;
ALTER TABLE coach_actions_new RENAME TO coach_actions;

CREATE INDEX coach_actions_by_athlete ON coach_actions (athlete_id, status);
