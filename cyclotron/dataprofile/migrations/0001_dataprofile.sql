-- dataprofile: the athlete data profile per day (D3 section 2; D2 section 13).
CREATE TABLE dataprofile_days (
    athlete_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    profile_json TEXT NOT NULL CHECK (json_valid(profile_json)),
    computed_utc TEXT NOT NULL,
    PRIMARY KEY (athlete_id, date)
) STRICT;
