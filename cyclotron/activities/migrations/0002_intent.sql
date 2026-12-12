-- JP 11 Dec: "What did you set out to do?" replaces v1's training labels, the off day goes, and the heart-rate
-- check is answered with a note for the coach instead of off day or keep label.
ALTER TABLE activities_input ADD COLUMN check_answered INTEGER NOT NULL DEFAULT 0 CHECK (check_answered IN (0, 1));
ALTER TABLE activities_input ADD COLUMN check_note TEXT;

UPDATE activities_input SET check_answered = 1
WHERE off_day = 1 OR activity_id IN (SELECT activity_id FROM activities_keep_label);

UPDATE activities_input SET label = CASE
    WHEN label = 'easy' THEN 'easy'
    WHEN label = 'endurance' THEN 'steady'
    WHEN label IN ('tempo', 'sweet_spot', 'threshold', 'vo2max', 'anaerobic') THEN 'hard'
    WHEN label IN ('group', 'gran_fondo', 'brevet', 'commute') THEN 'unstructured'
    ELSE label
END
WHERE label IS NOT NULL;

ALTER TABLE activities_input DROP COLUMN off_day;
DROP TABLE activities_keep_label;
