-- athletes: profile, dated values, dated ride settings, coach profile versions, coach settings (D3 section 2).
CREATE TABLE athletes_profiles (
    athlete_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    time_zone TEXT NOT NULL,
    sex TEXT CHECK (sex IS NULL OR sex IN ('female', 'male')),
    birth_date TEXT,
    power_meter INTEGER CHECK (power_meter IS NULL OR power_meter IN (0, 1)),
    chest_strap INTEGER CHECK (chest_strap IS NULL OR chest_strap IN (0, 1)),
    intensity_mix TEXT CHECK (intensity_mix IS NULL OR intensity_mix IN ('pyramidal', 'polarised', 'threshold')),
    onboarded_utc TEXT
) STRICT;

-- Dated values. Nothing is overwritten: a replaced row keeps replaced_utc (v1 decision 0110).
CREATE TABLE athletes_values (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('ftp', 'max_hr', 'weight', 'cp', 'w_prime', 'p5_baseline')),
    value REAL NOT NULL,
    valid_from_date TEXT NOT NULL,
    measured_utc TEXT,
    method TEXT,
    source TEXT NOT NULL,
    activity_id INTEGER,
    suggestion_id INTEGER,
    detail_json TEXT CHECK (detail_json IS NULL OR json_valid(detail_json)),
    entered_utc TEXT NOT NULL,
    replaced_utc TEXT
) STRICT;
CREATE INDEX athletes_values_by_kind ON athletes_values (athlete_id, kind, valid_from_date);

CREATE TABLE athletes_ride_settings (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('erg', 'spin_up_s', 'set_hr')),
    value REAL,
    valid_from_date TEXT NOT NULL,
    entered_utc TEXT NOT NULL
) STRICT;
CREATE INDEX athletes_ride_settings_by_kind ON athletes_ride_settings (athlete_id, kind, valid_from_date);

CREATE TABLE athletes_coach_profiles (
    id INTEGER PRIMARY KEY,
    athlete_id INTEGER NOT NULL,
    version INTEGER NOT NULL,
    schema_version INTEGER NOT NULL,
    sections_json TEXT NOT NULL CHECK (json_valid(sections_json) AND json_type(sections_json) = 'object'),
    source TEXT NOT NULL,
    created_utc TEXT NOT NULL,
    confirmed_utc TEXT,
    replaced_utc TEXT,
    UNIQUE (athlete_id, version)
) STRICT;

CREATE TABLE athletes_coach_settings (
    athlete_id INTEGER PRIMARY KEY,
    input_level TEXT NOT NULL CHECK (input_level IN ('reviews only', 'questions', 'suggestions')),
    detail TEXT NOT NULL CHECK (detail IN ('brief', 'standard', 'full')),
    encouragement TEXT NOT NULL CHECK (encouragement IN ('measured', 'moderate', 'plenty')),
    updated_utc TEXT NOT NULL
) STRICT;
