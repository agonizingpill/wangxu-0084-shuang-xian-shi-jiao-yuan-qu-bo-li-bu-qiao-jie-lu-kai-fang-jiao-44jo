"""Correct mislabeled reference outcomes, retire stale unsigned reports, and requeue them."""
from core.errors import DomainError
from core.jobs import enqueue
from domain.span_registry import span
from domain.transition_model import archive, digest


def correct(conn, code, reference, form, actor):
    deck = span(conn, code, lock=True)
    sample = conn.execute(
        "SELECT * FROM dew_reference_windows WHERE reference=%s AND span=%s",
        (reference, code),
    ).fetchone()
    if sample is None:
        raise DomainError(404, "Reference window not found on this span")
    if sample["wet_next"] == form.wet_next:
        raise DomainError(409, "Recorded label already matches the requested outcome")
    version = deck["archive_version"] + 1
    conn.execute(
        "UPDATE dew_reference_windows SET wet_next=%s WHERE reference=%s",
        (form.wet_next, reference),
    )
    conn.execute("UPDATE glass_spans SET archive_version=%s WHERE code=%s", (version, code))
    correction = conn.execute(
        """
        INSERT INTO dew_label_corrections(reference,span,previous_wet_next,corrected_wet_next,
                                          archive_version,reason,corrected_by)
        VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING *
        """, (reference, code, sample["wet_next"], form.wet_next, version, form.reason, actor),
    ).fetchone()
    current = digest(archive(conn, code))
    stale = conn.execute(
        """
        SELECT j.id, j.payload FROM jobs j
        JOIN span_checks sc ON sc.code = j.payload->>'check'
        WHERE j.kind='evaluate_panel_dew' AND j.status='succeeded' AND j.superseded_by IS NULL
          AND sc.span=%s AND j.result->>'archive_sha256' <> %s
          AND NOT EXISTS (SELECT 1 FROM span_openings o WHERE o.model_job=j.id)
        ORDER BY j.id
        """, (code, current),
    ).fetchall()
    retired = [
        {"job": job["id"], "replacement": replace_report(conn, job["id"], job["payload"], version)}
        for job in stale
    ]
    return {
        "correction": correction, "archive_version": version, "archive_sha256": current,
        "retired": retired,
    }


def replace_report(conn, job_id, payload, version):
    found = conn.execute(
        "SELECT replacement_job FROM dew_recompute_reports WHERE superseded_job=%s AND archive_version=%s",
        (job_id, version),
    ).fetchone()
    if found:
        return found["replacement_job"]
    replacement = enqueue(conn, "evaluate_panel_dew", {**payload, "supersedes": job_id})
    conn.execute("UPDATE jobs SET superseded_by=%s WHERE id=%s", (replacement["id"], job_id))
    return conn.execute(
        """
        INSERT INTO dew_recompute_reports(superseded_job,archive_version,replacement_job)
        VALUES(%s,%s,%s) RETURNING replacement_job
        """, (job_id, version, replacement["id"]),
    ).fetchone()["replacement_job"]


def label_history(conn, code, reference):
    span(conn, code)
    sample = conn.execute(
        "SELECT reference,span,wet_next FROM dew_reference_windows WHERE reference=%s AND span=%s",
        (reference, code),
    ).fetchone()
    if sample is None:
        raise DomainError(404, "Reference window not found on this span")
    corrections = conn.execute(
        """
        SELECT id,previous_wet_next,corrected_wet_next,archive_version,reason,corrected_by,corrected_at
        FROM dew_label_corrections WHERE reference=%s ORDER BY id
        """, (reference,),
    ).fetchall()
    return {
        "reference": reference, "span": code, "current_wet_next": sample["wet_next"],
        "corrections": corrections,
    }
