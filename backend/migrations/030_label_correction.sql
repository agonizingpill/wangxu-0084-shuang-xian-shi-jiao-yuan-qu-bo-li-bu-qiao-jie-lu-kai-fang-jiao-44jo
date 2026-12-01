ALTER TABLE glass_spans ADD COLUMN archive_version integer NOT NULL DEFAULT 1;
CREATE TABLE dew_label_corrections (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference text NOT NULL REFERENCES dew_reference_windows(reference),
    span text NOT NULL REFERENCES glass_spans(code),
    previous_wet_next boolean NOT NULL,
    corrected_wet_next boolean NOT NULL CHECK(previous_wet_next<>corrected_wet_next),
    archive_version integer NOT NULL,
    reason text NOT NULL,
    corrected_by text NOT NULL REFERENCES users(username),
    corrected_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX dew_label_corrections_reference ON dew_label_corrections(reference,id);
ALTER TABLE jobs ADD COLUMN superseded_by bigint REFERENCES jobs(id);
CREATE TABLE dew_recompute_reports (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    superseded_job bigint NOT NULL REFERENCES jobs(id),
    archive_version integer NOT NULL,
    replacement_job bigint NOT NULL UNIQUE REFERENCES jobs(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(superseded_job,archive_version)
);
ALTER TABLE span_openings ADD COLUMN wet_probability numeric(8,6);
ALTER TABLE span_openings ADD COLUMN finding text;
ALTER TABLE span_openings ADD COLUMN archive_version integer;
ALTER TABLE span_openings ADD COLUMN archive_sha256 text;
UPDATE span_openings o SET wet_probability=(j.result->>'wet_probability')::numeric,
    finding=j.result->>'finding',
    archive_version=COALESCE((j.result->>'archive_version')::integer,1),
    archive_sha256=j.result->>'archive_sha256'
FROM jobs j WHERE j.id=o.model_job;
ALTER TABLE span_openings ALTER COLUMN wet_probability SET NOT NULL;
ALTER TABLE span_openings ALTER COLUMN finding SET NOT NULL;
ALTER TABLE span_openings ALTER COLUMN archive_version SET NOT NULL;
ALTER TABLE span_openings ALTER COLUMN archive_sha256 SET NOT NULL;
