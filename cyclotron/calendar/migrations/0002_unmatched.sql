-- calendar: remember rides unmatched by hand so automatic matching does not re-match them.
-- STRICT table with athlete_id NOT NULL; no cross-module REFERENCES.

CREATE TABLE calendar_unmatched (
    athlete_id    INTEGER NOT NULL,
    activity_id   INTEGER NOT NULL,
    unmatched_utc TEXT NOT NULL CHECK (unmatched_utc IS strftime('%Y-%m-%dT%H:%M:%SZ', unmatched_utc)),
    PRIMARY KEY (athlete_id, activity_id)
) STRICT;
