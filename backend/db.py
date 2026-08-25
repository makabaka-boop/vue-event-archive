"""SQLite access layer for the event archive platform.

Uses only the Python standard library so the backend runs without any pip
install. All persistence lives in a single SQLite file next to this module.
"""
import json
import os
import sqlite3
import time
from datetime import datetime, timezone

DB_PATH = os.environ.get(
    "EVENT_ARCHIVE_DB",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "event_archive.db"),
)


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    summary     TEXT DEFAULT '',
    owner       TEXT DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'draft',   -- draft | published | archived
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id    INTEGER NOT NULL,
    name        TEXT NOT NULL,
    location    TEXT DEFAULT '',
    start_time  TEXT DEFAULT '',
    capacity    INTEGER DEFAULT 0,
    status      TEXT NOT NULL DEFAULT 'planned',  -- planned | open | closed
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS registrations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id    INTEGER NOT NULL,
    session_id  INTEGER,
    applicant   TEXT NOT NULL,
    contact     TEXT DEFAULT '',
    note        TEXT DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'pending',  -- pending | confirmed | cancelled
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS materials (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id    INTEGER NOT NULL,
    title       TEXT NOT NULL,
    kind        TEXT DEFAULT 'doc',
    link        TEXT DEFAULT '',
    note        TEXT DEFAULT '',
    created_at  TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reviews (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id    INTEGER NOT NULL,
    session_id  INTEGER,               -- null = review on the whole event
    reviewer    TEXT DEFAULT '',
    decision    TEXT DEFAULT 'comment',  -- comment | approved | changes_requested
    body        TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE SET NULL
);

-- Append-only audit trail: every meaningful change writes a version snapshot.
CREATE TABLE IF NOT EXISTS versions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id    INTEGER NOT NULL,
    action      TEXT NOT NULL,
    summary     TEXT DEFAULT '',
    snapshot    TEXT NOT NULL,          -- JSON blob of the event at this point
    created_at  TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
);
"""


def init_db():
    conn = get_conn()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
        if conn.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"] == 0:
            _seed(conn)
    finally:
        conn.close()


def _seed(conn):
    """Insert one illustrative event so the workbench isn't empty on first run."""
    ts = now_iso()
    cur = conn.execute(
        "INSERT INTO events (title, summary, owner, status, created_at, updated_at)"
        " VALUES (?,?,?,?,?,?)",
        ("示例：秋季技术开放日", "面向社区的线下技术分享，含多场次演讲。", "组织组", "draft", ts, ts),
    )
    eid = cur.lastrowid
    conn.execute(
        "INSERT INTO sessions (event_id, name, location, start_time, capacity, status,"
        " created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
        (eid, "上午主会场", "报告厅 A", "2026-09-10 09:30", 120, "planned", ts, ts),
    )
    _write_version(conn, eid, "created", "创建活动（示例数据）")
    conn.commit()


# ---------------------------------------------------------------------------
# Serialization helpers
# ---------------------------------------------------------------------------
def _row(row):
    return dict(row) if row is not None else None


def _rows(rows):
    return [dict(r) for r in rows]


def event_full(conn, event_id):
    """Return an event bundled with its children (used for snapshots + detail)."""
    ev = conn.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if ev is None:
        return None
    data = dict(ev)
    data["sessions"] = _rows(
        conn.execute(
            "SELECT * FROM sessions WHERE event_id=? ORDER BY id", (event_id,)
        ).fetchall()
    )
    data["registrations"] = _rows(
        conn.execute(
            "SELECT * FROM registrations WHERE event_id=? ORDER BY id DESC", (event_id,)
        ).fetchall()
    )
    data["materials"] = _rows(
        conn.execute(
            "SELECT * FROM materials WHERE event_id=? ORDER BY id DESC", (event_id,)
        ).fetchall()
    )
    data["reviews"] = _rows(
        conn.execute(
            "SELECT * FROM reviews WHERE event_id=? ORDER BY id DESC", (event_id,)
        ).fetchall()
    )
    return data


def _write_version(conn, event_id, action, summary):
    """Persist an audit snapshot of the current event state."""
    snap = event_full(conn, event_id)
    conn.execute(
        "INSERT INTO versions (event_id, action, summary, snapshot, created_at)"
        " VALUES (?,?,?,?,?)",
        (event_id, action, summary, json.dumps(snap, ensure_ascii=False), now_iso()),
    )


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------
def list_events(status=None, q=None):
    conn = get_conn()
    try:
        sql = "SELECT * FROM events"
        clauses, args = [], []
        if status:
            clauses.append("status=?")
            args.append(status)
        if q:
            clauses.append("(title LIKE ? OR summary LIKE ? OR owner LIKE ?)")
            like = f"%{q}%"
            args += [like, like, like]
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY updated_at DESC, id DESC"
        events = _rows(conn.execute(sql, args).fetchall())
        # attach light counts for the list view
        for e in events:
            e["session_count"] = conn.execute(
                "SELECT COUNT(*) c FROM sessions WHERE event_id=?", (e["id"],)
            ).fetchone()["c"]
            e["registration_count"] = conn.execute(
                "SELECT COUNT(*) c FROM registrations WHERE event_id=?", (e["id"],)
            ).fetchone()["c"]
            e["review_count"] = conn.execute(
                "SELECT COUNT(*) c FROM reviews WHERE event_id=?", (e["id"],)
            ).fetchone()["c"]
        return events
    finally:
        conn.close()


def get_event(event_id):
    conn = get_conn()
    try:
        data = event_full(conn, event_id)
        if data is None:
            return None
        data["versions"] = _rows(
            conn.execute(
                "SELECT id, action, summary, created_at FROM versions"
                " WHERE event_id=? ORDER BY id DESC",
                (event_id,),
            ).fetchall()
        )
        return data
    finally:
        conn.close()


def create_event(payload):
    conn = get_conn()
    try:
        ts = now_iso()
        cur = conn.execute(
            "INSERT INTO events (title, summary, owner, status, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?)",
            (
                payload.get("title", "未命名活动"),
                payload.get("summary", ""),
                payload.get("owner", ""),
                "draft",
                ts,
                ts,
            ),
        )
        eid = cur.lastrowid
        _write_version(conn, eid, "created", "创建活动")
        conn.commit()
        return get_event(eid)
    finally:
        conn.close()


def update_event(event_id, payload):
    conn = get_conn()
    try:
        ev = conn.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
        if ev is None:
            return None
        conn.execute(
            "UPDATE events SET title=?, summary=?, owner=?, updated_at=? WHERE id=?",
            (
                payload.get("title", ev["title"]),
                payload.get("summary", ev["summary"]),
                payload.get("owner", ev["owner"]),
                now_iso(),
                event_id,
            ),
        )
        _write_version(conn, event_id, "updated", "编辑活动信息")
        conn.commit()
        return get_event(event_id)
    finally:
        conn.close()


VALID_EVENT_STATUS = {"draft", "published", "archived"}


def set_event_status(event_id, status):
    if status not in VALID_EVENT_STATUS:
        raise ValueError(f"invalid event status: {status}")
    conn = get_conn()
    try:
        ev = conn.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
        if ev is None:
            return None
        conn.execute(
            "UPDATE events SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), event_id),
        )
        _write_version(
            conn, event_id, "status", f"状态变更：{ev['status']} → {status}"
        )
        conn.commit()
        return get_event(event_id)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------
VALID_SESSION_STATUS = {"planned", "open", "closed"}


def create_session(event_id, payload):
    conn = get_conn()
    try:
        if conn.execute("SELECT 1 FROM events WHERE id=?", (event_id,)).fetchone() is None:
            return None
        ts = now_iso()
        conn.execute(
            "INSERT INTO sessions (event_id, name, location, start_time, capacity,"
            " status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
            (
                event_id,
                payload.get("name", "新场次"),
                payload.get("location", ""),
                payload.get("start_time", ""),
                int(payload.get("capacity", 0) or 0),
                payload.get("status", "planned"),
                ts,
                ts,
            ),
        )
        _write_version(conn, event_id, "session_added", f"新增场次：{payload.get('name','新场次')}")
        conn.commit()
        return get_event(event_id)
    finally:
        conn.close()


def update_session(session_id, payload):
    conn = get_conn()
    try:
        s = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if s is None:
            return None
        status = payload.get("status", s["status"])
        if status not in VALID_SESSION_STATUS:
            raise ValueError(f"invalid session status: {status}")
        conn.execute(
            "UPDATE sessions SET name=?, location=?, start_time=?, capacity=?, status=?,"
            " updated_at=? WHERE id=?",
            (
                payload.get("name", s["name"]),
                payload.get("location", s["location"]),
                payload.get("start_time", s["start_time"]),
                int(payload.get("capacity", s["capacity"]) or 0),
                status,
                now_iso(),
                session_id,
            ),
        )
        note = f"编辑场次：{payload.get('name', s['name'])}"
        if status != s["status"]:
            note = f"场次状态变更：{s['name']}（{s['status']} → {status}）"
        _write_version(conn, s["event_id"], "session_updated", note)
        conn.commit()
        return get_event(s["event_id"])
    finally:
        conn.close()


def delete_session(session_id):
    conn = get_conn()
    try:
        s = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if s is None:
            return None
        conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
        _write_version(conn, s["event_id"], "session_removed", f"删除场次：{s['name']}")
        conn.commit()
        return get_event(s["event_id"])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Registrations
# ---------------------------------------------------------------------------
VALID_REG_STATUS = {"pending", "confirmed", "cancelled"}


def create_registration(event_id, payload):
    conn = get_conn()
    try:
        if conn.execute("SELECT 1 FROM events WHERE id=?", (event_id,)).fetchone() is None:
            return None
        ts = now_iso()
        sid = payload.get("session_id")
        conn.execute(
            "INSERT INTO registrations (event_id, session_id, applicant, contact, note,"
            " status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
            (
                event_id,
                int(sid) if sid else None,
                payload.get("applicant", ""),
                payload.get("contact", ""),
                payload.get("note", ""),
                "pending",
                ts,
                ts,
            ),
        )
        _write_version(conn, event_id, "registration_added", f"新增报名：{payload.get('applicant','')}")
        conn.commit()
        return get_event(event_id)
    finally:
        conn.close()


def set_registration_status(registration_id, status):
    if status not in VALID_REG_STATUS:
        raise ValueError(f"invalid registration status: {status}")
    conn = get_conn()
    try:
        r = conn.execute(
            "SELECT * FROM registrations WHERE id=?", (registration_id,)
        ).fetchone()
        if r is None:
            return None
        conn.execute(
            "UPDATE registrations SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), registration_id),
        )
        _write_version(
            conn,
            r["event_id"],
            "registration_status",
            f"报名状态变更：{r['applicant']}（{r['status']} → {status}）",
        )
        conn.commit()
        return get_event(r["event_id"])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def create_material(event_id, payload):
    conn = get_conn()
    try:
        if conn.execute("SELECT 1 FROM events WHERE id=?", (event_id,)).fetchone() is None:
            return None
        conn.execute(
            "INSERT INTO materials (event_id, title, kind, link, note, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (
                event_id,
                payload.get("title", "未命名素材"),
                payload.get("kind", "doc"),
                payload.get("link", ""),
                payload.get("note", ""),
                now_iso(),
            ),
        )
        _write_version(conn, event_id, "material_added", f"登记素材：{payload.get('title','')}")
        conn.commit()
        return get_event(event_id)
    finally:
        conn.close()


def delete_material(material_id):
    conn = get_conn()
    try:
        m = conn.execute("SELECT * FROM materials WHERE id=?", (material_id,)).fetchone()
        if m is None:
            return None
        conn.execute("DELETE FROM materials WHERE id=?", (material_id,))
        _write_version(conn, m["event_id"], "material_removed", f"删除素材：{m['title']}")
        conn.commit()
        return get_event(m["event_id"])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Reviews
# ---------------------------------------------------------------------------
def create_review(event_id, payload):
    conn = get_conn()
    try:
        if conn.execute("SELECT 1 FROM events WHERE id=?", (event_id,)).fetchone() is None:
            return None
        sid = payload.get("session_id")
        conn.execute(
            "INSERT INTO reviews (event_id, session_id, reviewer, decision, body,"
            " created_at) VALUES (?,?,?,?,?,?)",
            (
                event_id,
                int(sid) if sid else None,
                payload.get("reviewer", ""),
                payload.get("decision", "comment"),
                payload.get("body", ""),
                now_iso(),
            ),
        )
        scope = "场次" if sid else "活动"
        _write_version(conn, event_id, "review_added", f"新增{scope}审阅意见（{payload.get('decision','comment')}）")
        conn.commit()
        return get_event(event_id)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Versions / history
# ---------------------------------------------------------------------------
def list_versions(event_id):
    conn = get_conn()
    try:
        return _rows(
            conn.execute(
                "SELECT id, action, summary, created_at FROM versions"
                " WHERE event_id=? ORDER BY id DESC",
                (event_id,),
            ).fetchall()
        )
    finally:
        conn.close()


def get_version(version_id):
    conn = get_conn()
    try:
        v = conn.execute("SELECT * FROM versions WHERE id=?", (version_id,)).fetchone()
        if v is None:
            return None
        data = dict(v)
        data["snapshot"] = json.loads(data["snapshot"])
        return data
    finally:
        conn.close()
