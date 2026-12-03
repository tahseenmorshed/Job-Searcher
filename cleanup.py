"""Delete listings posted more than a few weeks ago, with everything saved about them.

A job's age is its posted_at, or first_seen_at when the site gave no posted date. Deleting a job
also deletes its triage results (evaluations), requirement lists (extractions, and their
requirements), ratings (assessments, and their assessment_criteria and jev_requests) and duplicate
pairs (job_matches). Listings that were hidden as duplicates of a deleted job are shown again.

What runs cost (runs, tasks, scrapes) and the prompts (prompt_versions) are kept, so spend totals
don't change.

Usage:
  python cleanup.py              # delete jobs posted more than 21 days ago (asks first)
  python cleanup.py --days 30    # a different age
  python cleanup.py --dry-run    # only show what would be deleted
"""

import argparse
from datetime import datetime, timedelta

import db
import tasks

DEFAULT_DAYS = 21

# Tables that hang off jobs, in the order they're counted for the preview. The ones below an
# assessment or extraction go with it (ON DELETE CASCADE); they're counted so the preview is complete.
COUNTS = {
    "jobs": "SELECT COUNT(*) FROM old_jobs",
    "evaluations": "SELECT COUNT(*) FROM evaluations WHERE job_id IN old_jobs",
    "extractions": "SELECT COUNT(*) FROM extractions WHERE job_id IN old_jobs",
    "requirements": """SELECT COUNT(*) FROM requirements WHERE extraction_id IN
                       (SELECT id FROM extractions WHERE job_id IN old_jobs)""",
    "assessments": "SELECT COUNT(*) FROM assessments WHERE job_id IN old_jobs",
    "assessment_criteria": """SELECT COUNT(*) FROM assessment_criteria WHERE assessment_id IN
                              (SELECT id FROM assessments WHERE job_id IN old_jobs)""",
    "jev_requests": """SELECT COUNT(*) FROM jev_requests WHERE assessment_id IN
                       (SELECT id FROM assessments WHERE job_id IN old_jobs)""",
    "job_matches": "SELECT COUNT(*) FROM job_matches WHERE job_id IN old_jobs OR other_job_id IN old_jobs",
    "duplicates_unhidden": """SELECT COUNT(*) FROM jobs WHERE duplicate_of IN old_jobs
                              AND id NOT IN old_jobs""",
}


def parse(value):
    """A stored date as a naive datetime, or None. Sites store '2026-11-20T03:00:00Z' or '2026-11-20'."""
    try:
        return datetime.fromisoformat((value or "").replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def old_job_ids(conn, days):
    """Jobs posted (or, without a posted date, first seen) more than `days` days ago."""
    cutoff = datetime.now() - timedelta(days=days)
    ids = []
    for row in conn.execute("SELECT id, posted_at, first_seen_at FROM jobs"):
        when = parse(row["posted_at"]) or parse(row["first_seen_at"])
        if when and when < cutoff:
            ids.append(row["id"])
    return ids


def _load(conn, ids):
    # A temp table instead of "IN (?, ?, ...)", which has a limit on how many values it takes.
    conn.execute("CREATE TEMP TABLE IF NOT EXISTS old_jobs (id INTEGER PRIMARY KEY)")
    conn.execute("DELETE FROM old_jobs")
    conn.executemany("INSERT INTO old_jobs (id) VALUES (?)", ((i,) for i in ids))


def preview(conn, days=DEFAULT_DAYS):
    """How many rows deleting would remove from each table. Changes nothing."""
    _load(conn, old_job_ids(conn, days))
    counts = {table: conn.execute(sql).fetchone()[0] for table, sql in COUNTS.items()}
    conn.rollback()
    return {"days": days, "counts": counts}


def delete(conn, days=DEFAULT_DAYS):
    """Delete old jobs and everything that points at them, all at once or not at all.
    Refuses while a run is going, since it may be saving results for these jobs."""
    busy = conn.execute(f"SELECT id FROM tasks WHERE status IN ({','.join('?' * len(tasks.UNFINISHED))})",
                        tasks.UNFINISHED).fetchone()
    if busy:
        raise tasks.AlreadyRunning(busy["id"])
    with conn:  # one transaction: commits at the end, rolls back on any error
        _load(conn, old_job_ids(conn, days))
        counts = {table: conn.execute(sql).fetchone()[0] for table, sql in COUNTS.items()}
        conn.execute("UPDATE jobs SET duplicate_of = NULL WHERE duplicate_of IN old_jobs")
        conn.execute("DELETE FROM job_matches WHERE job_id IN old_jobs OR other_job_id IN old_jobs")
        conn.execute("DELETE FROM evaluations WHERE job_id IN old_jobs")
        conn.execute("DELETE FROM assessments WHERE job_id IN old_jobs")  # + criteria, jev_requests
        conn.execute("DELETE FROM extractions WHERE job_id IN old_jobs")  # + requirements
        conn.execute("DELETE FROM jobs WHERE id IN old_jobs")
        conn.execute("DELETE FROM old_jobs")
    return {"days": days, "counts": counts}


def show(counts):
    width = max(map(len, counts))
    for table, n in counts.items():
        print(f"  {table:<{width}}  {n}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS, help=f"age in days (default {DEFAULT_DAYS})")
    parser.add_argument("--dry-run", action="store_true", help="show what would be deleted, change nothing")
    args = parser.parse_args()

    conn = db.connect()
    counts = preview(conn, args.days)["counts"]
    print(f"Jobs posted more than {args.days} days ago:")
    show(counts)
    if args.dry_run or counts["jobs"] == 0:
        return
    if input(f"Delete {counts['jobs']} jobs and everything above? [y/N] ").strip().lower() != "y":
        print("Nothing deleted.")
        return
    try:
        delete(conn, args.days)
    except tasks.AlreadyRunning as e:
        print(f"Task {e.task_id} is still running; try again when it's finished.")
        return
    print(f"Deleted {counts['jobs']} jobs.")


if __name__ == "__main__":
    main()
