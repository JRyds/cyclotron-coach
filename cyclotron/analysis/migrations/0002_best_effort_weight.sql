-- The weight each best effort was worked out with, so the Cycling VO2 max history reads stored rows (not every bundle).
ALTER TABLE analysis_best_efforts ADD COLUMN weight_kg REAL;
