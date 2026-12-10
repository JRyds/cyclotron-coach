-- settings: shared admin settings (D3 section 2). Secrets are stored encrypted only.
CREATE TABLE settings_values (
    key TEXT PRIMARY KEY,
    value TEXT,
    value_encrypted TEXT,
    updated_utc TEXT NOT NULL,
    CHECK ((value IS NULL) <> (value_encrypted IS NULL))
) STRICT;
