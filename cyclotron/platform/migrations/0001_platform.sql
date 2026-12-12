-- platform: the migration record and the event log.
CREATE TABLE platform_migrations (
    module TEXT NOT NULL,
    number INTEGER NOT NULL,
    applied_utc TEXT NOT NULL,
    PRIMARY KEY (module, number)
) STRICT;

CREATE TABLE platform_events (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER,
    module TEXT NOT NULL,
    kind TEXT NOT NULL,
    level TEXT NOT NULL,
    text TEXT NOT NULL,
    utc TEXT NOT NULL
) STRICT;

CREATE INDEX platform_events_athlete ON platform_events (athlete_id, id);
