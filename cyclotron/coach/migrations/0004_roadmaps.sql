-- coach: add coach_roadmaps table and allow 'roadmap' action kind (Slice 4).
-- The migration runner disables foreign_keys for each step and runs PRAGMA foreign_key_check before commit.

CREATE TABLE IF NOT EXISTS coach_roadmaps (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    goal_label TEXT NOT NULL,
    goal_date TEXT,
    discipline TEXT,
    weeks_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'superseded')),
    action_id INTEGER,
    created_utc TEXT NOT NULL,
    superseded_utc TEXT
) STRICT;

CREATE INDEX IF NOT EXISTS idx_coach_roadmaps_athlete ON coach_roadmaps (athlete_id, status);

CREATE TABLE coach_actions_new (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL REFERENCES coach_messages (id),
    kind TEXT NOT NULL CHECK (kind IN ('coach_profile', 'test', 'intensity_mix', 'break', 'plan', 'roadmap')),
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
