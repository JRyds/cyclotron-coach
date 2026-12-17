"""Coach threads, messages, packages and action cards (D3 section 2)."""

import hashlib
import json

from cyclotron.platform import api as platform


def thread_for(athlete_id: int, kind: str, activity_id: int | None = None, create: bool = True) -> int | None:
    """The athlete's thread of a kind (one per activity; the newest general or onboarding one)."""
    with platform.connect() as conn:
        if activity_id is not None:
            row = conn.execute("SELECT id FROM coach_threads WHERE athlete_id = ? AND kind = 'activity' AND "
                               "activity_id = ?", (athlete_id, activity_id)).fetchone()  # fmt: skip
        else:
            row = conn.execute("SELECT id FROM coach_threads WHERE athlete_id = ? AND kind = ? ORDER BY id DESC "
                               "LIMIT 1", (athlete_id, kind)).fetchone()  # fmt: skip
        if row or not create:
            return row["id"] if row else None
        cur = conn.execute(
            "INSERT INTO coach_threads (athlete_id, kind, activity_id, created_utc) VALUES (?, ?, ?, ?)",
            (athlete_id, kind, activity_id, platform.utc_now()),
        )
        return cur.lastrowid


def new_thread(athlete_id: int, kind: str) -> int:
    with platform.connect() as conn:
        cur = conn.execute("INSERT INTO coach_threads (athlete_id, kind, created_utc) VALUES (?, ?, ?)",
                           (athlete_id, kind, platform.utc_now()))  # fmt: skip
        return cur.lastrowid


def thread_row(athlete_id: int, thread_id: int) -> dict | None:
    with platform.connect() as conn:
        row = conn.execute("SELECT * FROM coach_threads WHERE id = ? AND athlete_id = ?",
                           (thread_id, athlete_id)).fetchone()  # fmt: skip
    return dict(row) if row else None


def threads(athlete_id: int, kinds: tuple[str, ...] = ("activity",)) -> list[dict]:
    marks = ", ".join("?" * len(kinds))
    with platform.connect() as conn:
        rows = conn.execute(f"SELECT * FROM coach_threads WHERE athlete_id = ? AND kind IN ({marks}) ORDER BY id DESC",
                            (athlete_id, *kinds)).fetchall()  # fmt: skip
    return [dict(r) for r in rows]


def mark_seen(athlete_id: int, thread_id: int) -> None:
    with platform.connect() as conn:
        conn.execute("UPDATE coach_threads SET seen_utc = ? WHERE id = ? AND athlete_id = ?",
                     (platform.utc_now(), thread_id, athlete_id))  # fmt: skip


def save_package(athlete_id: int, sections: dict, rendered: str) -> int:
    """Store the package a call was sent; an identical one is reused."""
    digest = hashlib.sha256(rendered.encode()).hexdigest()
    with platform.connect() as conn:
        row = conn.execute("SELECT id FROM coach_packages WHERE athlete_id = ? AND sha256 = ?",
                           (athlete_id, digest)).fetchone()  # fmt: skip
        if row:
            return row["id"]
        cur = conn.execute(
            "INSERT INTO coach_packages (athlete_id, sections_json, rendered_text, sha256, built_utc) "
            "VALUES (?, ?, ?, ?, ?)",
            (athlete_id, json.dumps(sections, sort_keys=True), rendered, digest, platform.utc_now()),
        )
        return cur.lastrowid


def package(athlete_id: int, package_id: int) -> dict | None:
    with platform.connect() as conn:
        row = conn.execute("SELECT * FROM coach_packages WHERE id = ? AND athlete_id = ?",
                           (package_id, athlete_id)).fetchone()  # fmt: skip
    if row is None:
        return None
    return {"sections": json.loads(row["sections_json"]), "text": row["rendered_text"], "built_utc": row["built_utc"]}


def link_calls_to_package(athlete_id: int, package_id: int, calls: list[tuple[int, bool]]) -> None:
    """Link every call made for one request (refused tries included) to its saved package."""
    if not calls:
        return
    with platform.connect() as conn:
        for call_id, refused in calls:
            conn.execute(
                "UPDATE coach_calls SET package_id = ?, refused = ? WHERE id = ? AND athlete_id = ?",
                (package_id, int(refused), call_id, athlete_id),
            )


def mark_call_refused(athlete_id: int, call_id: int) -> None:
    """Mark a call row as refused even if no package is saved."""
    with platform.connect() as conn:
        conn.execute("UPDATE coach_calls SET refused = 1 WHERE id = ? AND athlete_id = ?", (call_id, athlete_id))


def calls_for_package(athlete_id: int, package_id: int) -> list[dict]:
    """Each call that was sent this package (refused tries included), oldest first, with its token counts."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT c.* FROM coach_calls c LEFT JOIN coach_messages m ON m.call_id = c.id "
            "WHERE (c.package_id = ? OR m.package_id = ?) AND c.athlete_id = ? ORDER BY c.started_utc, c.id",
            (package_id, package_id, athlete_id),
        ).fetchall()
    return [dict(r) for r in rows]


def calls_by_ids(athlete_id: int, call_ids: list[int]) -> list[dict]:
    """Recorded coach_calls rows for specific call ids, oldest first."""
    if not call_ids:
        return []
    marks = ", ".join("?" * len(call_ids))
    with platform.connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM coach_calls WHERE athlete_id = ? AND id IN ({marks}) ORDER BY started_utc, id",
            (athlete_id, *call_ids),
        ).fetchall()
    return [dict(r) for r in rows]


def add_message(athlete_id: int, thread_id: int, role: str, kind: str, text: str, body: dict | None = None,
                package_id: int | None = None, call_id: int | None = None, sources: dict | None = None) -> int:  # fmt: skip
    with platform.connect() as conn:
        version = None
        if kind == "note":
            last = conn.execute("SELECT MAX(note_version) FROM coach_messages WHERE thread_id = ?",
                                (thread_id,)).fetchone()[0]  # fmt: skip
            version = (last or 0) + 1
        cur = conn.execute(
            "INSERT INTO coach_messages (thread_id, athlete_id, role, kind, note_version, sources_json, text, "
            "body_json, package_id, call_id, created_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (thread_id, athlete_id, role, kind, version, json.dumps(sources) if sources is not None else None, text,
             json.dumps(body) if body is not None else None, package_id, call_id, platform.utc_now()),
        )  # fmt: skip
        return cur.lastrowid


DECISION_STATUSES = ("accepted", "declined", "superseded")


def message_row(athlete_id: int, message_id: int) -> dict | None:
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT * FROM coach_messages WHERE id = ? AND athlete_id = ?",
            (message_id, athlete_id),
        ).fetchone()
    if row is None:
        return None
    item = dict(row)
    item["body"] = json.loads(item.pop("body_json")) if item["body_json"] else None
    item["sources"] = json.loads(item.pop("sources_json")) if item["sources_json"] else None
    return item


def messages(athlete_id: int, thread_id: int) -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute("SELECT * FROM coach_messages WHERE thread_id = ? AND athlete_id = ? ORDER BY id",
                            (thread_id, athlete_id)).fetchall()  # fmt: skip
        ids = [r["id"] for r in rows]
        by_msg: dict[int, list[dict]] = {}
        if ids:
            marks = ", ".join("?" * len(ids))
            arows = conn.execute(
                f"SELECT id, message_id, kind, proposal_json, status FROM coach_actions "
                f"WHERE athlete_id = ? AND message_id IN ({marks}) ORDER BY id",
                (athlete_id, *ids),
            ).fetchall()
            for a in arows:
                proposal = json.loads(a["proposal_json"])
                by_msg.setdefault(a["message_id"], []).append(
                    {
                        "id": a["id"],
                        "kind": a["kind"],
                        "summary": proposal.get("summary", ""),
                        "status": a["status"],
                    }
                )
    out = []
    for r in rows:
        item = dict(r)
        item["body"] = json.loads(item.pop("body_json")) if item["body_json"] else None
        item["sources"] = json.loads(item.pop("sources_json")) if item["sources_json"] else None
        item["actions"] = by_msg.get(item["id"], [])
        out.append(item)
    return out


def add_action(athlete_id: int, message_id: int, kind: str, proposal: dict, *, conn=None) -> int:
    def _run(c) -> int:
        cur = c.execute(
            "INSERT INTO coach_actions (athlete_id, message_id, kind, proposal_json) VALUES (?, ?, ?, ?)",
            (athlete_id, message_id, kind, json.dumps(proposal)),
        )
        return cur.lastrowid

    if conn is not None:
        return _run(conn)
    with platform.connect() as own:
        return _run(own)


def actions(athlete_id: int, status: str | None = None) -> list[dict]:
    query = "SELECT * FROM coach_actions WHERE athlete_id = ?" + (" AND status = ?" if status else "") + " ORDER BY id"
    with platform.connect() as conn:
        rows = conn.execute(query, (athlete_id, status) if status else (athlete_id,)).fetchall()
    return [{**dict(r), "proposal": json.loads(r["proposal_json"])} for r in rows]


def open_actions(athlete_id: int, kind: str) -> list[dict]:
    """Open action cards of one kind for an athlete, oldest first."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM coach_actions WHERE athlete_id = ? AND kind = ? AND status = 'open' ORDER BY id",
            (athlete_id, kind),
        ).fetchall()
    return [{**dict(r), "proposal": json.loads(r["proposal_json"])} for r in rows]


def supersede_open(athlete_id: int, kind: str, exclude_id: int | None = None, *, conn=None) -> int:
    """Close all open actions of one kind for an athlete as superseded (optionally keeping exclude_id open)."""

    def _run(c) -> int:
        if exclude_id is None:
            cur = c.execute(
                "UPDATE coach_actions SET status = 'superseded', decided_utc = ? "
                "WHERE athlete_id = ? AND kind = ? AND status = 'open'",
                (platform.utc_now(), athlete_id, kind),
            )
        else:
            cur = c.execute(
                "UPDATE coach_actions SET status = 'superseded', decided_utc = ? "
                "WHERE athlete_id = ? AND kind = ? AND status = 'open' AND id != ?",
                (platform.utc_now(), athlete_id, kind, exclude_id),
            )
        return cur.rowcount

    if conn is not None:
        return _run(conn)
    with platform.connect() as own:
        return _run(own)


def decide(athlete_id: int, action_id: int, status: str) -> bool:
    if status not in DECISION_STATUSES:
        raise ValueError(f"Unknown action status: {status}")
    with platform.connect() as conn:
        cur = conn.execute("UPDATE coach_actions SET status = ?, decided_utc = ? WHERE id = ? AND athlete_id = ? "
                           "AND status = 'open'", (status, platform.utc_now(), action_id, athlete_id))  # fmt: skip
        return cur.rowcount == 1


def noted_activities(athlete_id: int) -> frozenset[int]:
    """Activity ids that already have at least one coach note (used by calendar intent-copy rule, decision 2)."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT t.activity_id FROM coach_threads t JOIN coach_messages m ON m.thread_id = t.id "
            "WHERE t.athlete_id = ? AND t.kind = 'activity' AND t.activity_id IS NOT NULL AND m.kind = 'note'",
            (athlete_id,),
        ).fetchall()
    return frozenset(r[0] for r in rows)


def supersede_before(athlete_id: int, cutoff_utc: str) -> int:
    """Mark all open action cards created before cutoff_utc as superseded (old-notes cutoff, onboarding.md §6)."""
    with platform.connect() as conn:
        cur = conn.execute(
            "UPDATE coach_actions SET status = 'superseded', decided_utc = ? "
            "WHERE athlete_id = ? AND status = 'open' AND message_id IN ("
            "SELECT id FROM coach_messages WHERE athlete_id = ? AND created_utc < ?)",
            (platform.utc_now(), athlete_id, athlete_id, cutoff_utc),
        )
        return cur.rowcount


def clear_for_restart(athlete_id: int) -> dict[str, int]:
    """Delete threads, messages, cards and packages for one athlete while keeping coach_calls for spending."""
    with platform.connect() as conn:
        actions_n = conn.execute("DELETE FROM coach_actions WHERE athlete_id = ?", (athlete_id,)).rowcount
        msgs_n = conn.execute("DELETE FROM coach_messages WHERE athlete_id = ?", (athlete_id,)).rowcount
        threads_n = conn.execute("DELETE FROM coach_threads WHERE athlete_id = ?", (athlete_id,)).rowcount
        conn.execute("UPDATE coach_calls SET package_id = NULL WHERE athlete_id = ?", (athlete_id,))
        pkgs_n = conn.execute("DELETE FROM coach_packages WHERE athlete_id = ?", (athlete_id,)).rowcount
    return {"actions": actions_n, "messages": msgs_n, "threads": threads_n, "packages": pkgs_n}
