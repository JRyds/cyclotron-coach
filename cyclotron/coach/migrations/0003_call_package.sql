-- coach: link every call (including refused tries) to its saved package and mark refused tries.
ALTER TABLE coach_calls ADD COLUMN package_id INTEGER REFERENCES coach_packages (id);
ALTER TABLE coach_calls ADD COLUMN refused INTEGER NOT NULL DEFAULT 0 CHECK (refused IN (0, 1));
CREATE INDEX coach_calls_by_package ON coach_calls (athlete_id, package_id, started_utc);
