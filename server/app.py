import os
import json
import sqlite3
from datetime import datetime

from flask import Flask, g, jsonify, request
from flask_cors import CORS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "app.db")

EVENT_STATUSES = ("draft", "published", "archived")
SESSION_STATUSES = ("scheduled", "finished", "cancelled")
REGISTRATION_STATUSES = ("pending", "confirmed", "rejected", "cancelled")
REVIEW_RESULTS = ("approved", "changes", "rejected")
MATERIAL_KINDS = ("doc", "image", "video", "link", "other")

EVENT_TRANSITIONS = {
    "draft": ["published"],
    "published": ["draft", "archived"],
    "archived": ["published"],
}
SESSION_TRANSITIONS = {
    "scheduled": ["finished", "cancelled"],
    "cancelled": ["scheduled"],
    "finished": [],
}
REGISTRATION_TRANSITIONS = {
    "pending": ["confirmed", "rejected", "cancelled"],
    "confirmed": ["cancelled"],
    "rejected": ["pending"],
    "cancelled": ["pending"],
}

STATUS_LABELS = {
    "event": {"draft": "草稿", "published": "已发布", "archived": "已归档"},
    "session": {"scheduled": "待进行", "finished": "已结束", "cancelled": "已取消"},
    "registration": {
        "pending": "待确认",
        "confirmed": "已确认",
        "rejected": "已谢绝",
        "cancelled": "已取消",
    },
    "review": {"approved": "通过", "changes": "需修改", "rejected": "不通过"},
}

app = Flask(__name__)
CORS(app)


# ---------------------------------------------------------------------------
# 数据库
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        os.makedirs(DATA_DIR, exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT DEFAULT '',
    location    TEXT DEFAULT '',
    owner       TEXT DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'draft',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id   INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    start_time TEXT DEFAULT '',
    end_time   TEXT DEFAULT '',
    location   TEXT DEFAULT '',
    capacity   INTEGER DEFAULT 0,
    status     TEXT NOT NULL DEFAULT 'scheduled',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS registrations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id   INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    session_id INTEGER REFERENCES sessions(id) ON DELETE SET NULL,
    name       TEXT NOT NULL,
    contact    TEXT DEFAULT '',
    org        TEXT DEFAULT '',
    note       TEXT DEFAULT '',
    status     TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS materials (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id   INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    session_id INTEGER REFERENCES sessions(id) ON DELETE SET NULL,
    title      TEXT NOT NULL,
    kind       TEXT NOT NULL DEFAULT 'doc',
    url        TEXT DEFAULT '',
    note       TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id   INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    session_id INTEGER REFERENCES sessions(id) ON DELETE SET NULL,
    author     TEXT DEFAULT '',
    result     TEXT NOT NULL DEFAULT 'changes',
    content    TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id   INTEGER NOT NULL,
    event_id    INTEGER,
    action      TEXT NOT NULL,
    summary     TEXT DEFAULT '',
    snapshot    TEXT DEFAULT '{}',
    actor       TEXT DEFAULT '协作员',
    created_at  TEXT NOT NULL
);
"""


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------
def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def row_to_dict(row):
    return dict(row) if row is not None else None


def get_or_404(db, table, entity_id):
    row = db.execute(f"SELECT * FROM {table} WHERE id = ?", (entity_id,)).fetchone()
    if row is None:
        api_error(f"记录不存在: {table}#{entity_id}", 404)
    return row


def api_error(message, code=400):
    from flask import abort

    abort(code, description=message)


def record_history(db, entity_type, entity_id, event_id, action, summary, snapshot, actor):
    db.execute(
        """INSERT INTO history (entity_type, entity_id, event_id, action, summary, snapshot, actor, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            entity_type,
            entity_id,
            event_id,
            action,
            summary,
            json.dumps(snapshot, ensure_ascii=False),
            actor or "协作员",
            now(),
        ),
    )


def actor_from_payload():
    data = request.get_json(silent=True) or {}
    return (data.get("actor") or "协作员").strip() or "协作员"


def status_label(kind, status):
    return STATUS_LABELS.get(kind, {}).get(status, status)


# ---------------------------------------------------------------------------
# 工作台与活动
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return jsonify({"ok": True, "time": now()})


@app.get("/api/workbench")
def workbench():
    db = get_db()
    stats = {
        "events_total": db.execute("SELECT COUNT(*) c FROM events").fetchone()["c"],
        "events_draft": db.execute("SELECT COUNT(*) c FROM events WHERE status='draft'").fetchone()["c"],
        "events_published": db.execute("SELECT COUNT(*) c FROM events WHERE status='published'").fetchone()["c"],
        "events_archived": db.execute("SELECT COUNT(*) c FROM events WHERE status='archived'").fetchone()["c"],
        "registrations_pending": db.execute(
            "SELECT COUNT(*) c FROM registrations WHERE status='pending'"
        ).fetchone()["c"],
        "sessions_scheduled": db.execute(
            "SELECT COUNT(*) c FROM sessions WHERE status='scheduled'"
        ).fetchone()["c"],
        "reviews_total": db.execute("SELECT COUNT(*) c FROM reviews").fetchone()["c"],
    }
    recent_events = [
        row_to_dict(r)
        for r in db.execute(
            "SELECT * FROM events ORDER BY updated_at DESC LIMIT 6"
        ).fetchall()
    ]
    pending_regs = [
        row_to_dict(r)
        for r in db.execute(
            """SELECT r.*, e.title AS event_title, s.name AS session_name
               FROM registrations r
               LEFT JOIN events e ON e.id = r.event_id
               LEFT JOIN sessions s ON s.id = r.session_id
               WHERE r.status = 'pending'
               ORDER BY r.created_at DESC LIMIT 8"""
        ).fetchall()
    ]
    latest_history = [
        row_to_dict(r)
        for r in db.execute(
            """SELECT h.*, e.title AS event_title
               FROM history h LEFT JOIN events e ON e.id = h.event_id
               ORDER BY h.created_at DESC LIMIT 10"""
        ).fetchall()
    ]
    return jsonify(
        {
            "stats": stats,
            "recent_events": recent_events,
            "pending_registrations": pending_regs,
            "latest_history": latest_history,
        }
    )


@app.get("/api/events")
def list_events():
    db = get_db()
    status = request.args.get("status", "").strip()
    q = request.args.get("q", "").strip()
    sql = "SELECT * FROM events WHERE 1=1"
    params = []
    if status in EVENT_STATUSES:
        sql += " AND status = ?"
        params.append(status)
    if q:
        sql += " AND (title LIKE ? OR owner LIKE ? OR location LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    sql += " ORDER BY updated_at DESC"
    events = [row_to_dict(r) for r in db.execute(sql, params).fetchall()]
    for ev in events:
        ev["session_count"] = db.execute(
            "SELECT COUNT(*) c FROM sessions WHERE event_id=?", (ev["id"],)
        ).fetchone()["c"]
        ev["registration_count"] = db.execute(
            "SELECT COUNT(*) c FROM registrations WHERE event_id=?", (ev["id"],)
        ).fetchone()["c"]
        ev["material_count"] = db.execute(
            "SELECT COUNT(*) c FROM materials WHERE event_id=?", (ev["id"],)
        ).fetchone()["c"]
        ev["review_count"] = db.execute(
            "SELECT COUNT(*) c FROM reviews WHERE event_id=?", (ev["id"],)
        ).fetchone()["c"]
    return jsonify({"items": events})


@app.post("/api/events")
def create_event():
    db = get_db()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        api_error("活动名称不能为空")
    ts = now()
    cur = db.execute(
        """INSERT INTO events (title, description, location, owner, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, 'draft', ?, ?)""",
        (
            title,
            data.get("description", "").strip(),
            data.get("location", "").strip(),
            data.get("owner", "").strip() or "协作员",
            ts,
            ts,
        ),
    )
    event_id = cur.lastrowid
    row = row_to_dict(db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone())
    record_history(
        db, "event", event_id, event_id, "create",
        f"新建活动「{row['title']}」，状态：草稿", row, actor_from_payload()
    )
    db.commit()
    return jsonify(row), 201


@app.get("/api/events/<int:event_id>")
def get_event(event_id):
    db = get_db()
    event = row_to_dict(get_or_404(db, "events", event_id))
    sessions = []
    for s in db.execute(
        "SELECT * FROM sessions WHERE event_id=? ORDER BY start_time, id", (event_id,)
    ).fetchall():
        item = row_to_dict(s)
        item["registration_count"] = db.execute(
            "SELECT COUNT(*) c FROM registrations WHERE session_id=?", (item["id"],)
        ).fetchone()["c"]
        item["confirmed_count"] = db.execute(
            "SELECT COUNT(*) c FROM registrations WHERE session_id=? AND status='confirmed'",
            (item["id"],),
        ).fetchone()["c"]
        sessions.append(item)
    registrations = [
        row_to_dict(r)
        for r in db.execute(
            """SELECT r.*, s.name AS session_name FROM registrations r
               LEFT JOIN sessions s ON s.id = r.session_id
               WHERE r.event_id=? ORDER BY r.created_at DESC""",
            (event_id,),
        ).fetchall()
    ]
    materials = [
        row_to_dict(r)
        for r in db.execute(
            """SELECT m.*, s.name AS session_name FROM materials m
               LEFT JOIN sessions s ON s.id = m.session_id
               WHERE m.event_id=? ORDER BY m.created_at DESC""",
            (event_id,),
        ).fetchall()
    ]
    reviews = [
        row_to_dict(r)
        for r in db.execute(
            """SELECT v.*, s.name AS session_name FROM reviews v
               LEFT JOIN sessions s ON s.id = v.session_id
               WHERE v.event_id=? ORDER BY v.created_at DESC""",
            (event_id,),
        ).fetchall()
    ]
    return jsonify(
        {
            "event": event,
            "sessions": sessions,
            "registrations": registrations,
            "materials": materials,
            "reviews": reviews,
        }
    )


@app.put("/api/events/<int:event_id>")
def update_event(event_id):
    db = get_db()
    row = get_or_404(db, "events", event_id)
    before = row_to_dict(row)
    data = request.get_json(silent=True) or {}
    fields = {}
    for key in ("title", "description", "location", "owner"):
        if key in data:
            fields[key] = (data.get(key) or "").strip()
    if not fields.get("title", before["title"]):
        api_error("活动名称不能为空")
    fields["updated_at"] = now()
    sets = ", ".join(f"{k} = ?" for k in fields)
    db.execute(f"UPDATE events SET {sets} WHERE id=?", (*fields.values(), event_id))
    after = row_to_dict(db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone())
    changed = [k for k in ("title", "description", "location", "owner") if before.get(k) != after.get(k)]
    if changed:
        label_map = {"title": "名称", "description": "说明", "location": "地点", "owner": "负责人"}
        summary = "修改活动资料：" + "、".join(label_map[c] for c in changed)
        record_history(db, "event", event_id, event_id, "update", summary, after, actor_from_payload())
    db.commit()
    return jsonify(after)


@app.patch("/api/events/<int:event_id>/status")
def change_event_status(event_id):
    db = get_db()
    row = get_or_404(db, "events", event_id)
    data = request.get_json(silent=True) or {}
    target = (data.get("status") or "").strip()
    if target not in EVENT_STATUSES:
        api_error(f"无效状态：{target}")
    current = row["status"]
    if target == current:
        api_error("活动已是该状态")
    if target not in EVENT_TRANSITIONS.get(current, []):
        api_error(f"不允许从「{status_label('event', current)}」变更为「{status_label('event', target)}」")
    db.execute(
        "UPDATE events SET status=?, updated_at=? WHERE id=?", (target, now(), event_id)
    )
    after = row_to_dict(db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone())
    record_history(
        db, "event", event_id, event_id, "status_change",
        f"活动状态：{status_label('event', current)} → {status_label('event', target)}",
        after, actor_from_payload()
    )
    db.commit()
    return jsonify(after)


# ---------------------------------------------------------------------------
# 场次
# ---------------------------------------------------------------------------
@app.post("/api/events/<int:event_id>/sessions")
def create_session(event_id):
    db = get_db()
    get_or_404(db, "events", event_id)
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        api_error("场次名称不能为空")
    ts = now()
    cur = db.execute(
        """INSERT INTO sessions (event_id, name, start_time, end_time, location, capacity, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, 'scheduled', ?, ?)""",
        (
            event_id,
            name,
            data.get("start_time", "").strip(),
            data.get("end_time", "").strip(),
            data.get("location", "").strip(),
            int(data.get("capacity") or 0),
            ts,
            ts,
        ),
    )
    sid = cur.lastrowid
    row = row_to_dict(db.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone())
    record_history(
        db, "session", sid, event_id, "create",
        f"新增场次「{row['name']}」，状态：待进行", row, actor_from_payload()
    )
    db.commit()
    return jsonify(row), 201


@app.put("/api/sessions/<int:session_id>")
def update_session(session_id):
    db = get_db()
    row = get_or_404(db, "sessions", session_id)
    before = row_to_dict(row)
    data = request.get_json(silent=True) or {}
    fields = {}
    for key in ("name", "start_time", "end_time", "location"):
        if key in data:
            fields[key] = (data.get(key) or "").strip()
    if "capacity" in data:
        try:
            fields["capacity"] = int(data.get("capacity") or 0)
        except (TypeError, ValueError):
            api_error("人数上限必须是数字")
    if not fields.get("name", before["name"]):
        api_error("场次名称不能为空")
    fields["updated_at"] = now()
    sets = ", ".join(f"{k} = ?" for k in fields)
    db.execute(f"UPDATE sessions SET {sets} WHERE id=?", (*fields.values(), session_id))
    after = row_to_dict(db.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
    changed = [k for k in ("name", "start_time", "end_time", "location", "capacity") if before.get(k) != after.get(k)]
    if changed:
        label_map = {"name": "名称", "start_time": "开始时间", "end_time": "结束时间", "location": "地点", "capacity": "人数上限"}
        record_history(
            db, "session", session_id, after["event_id"], "update",
            f"修改场次「{after['name']}」：" + "、".join(label_map[c] for c in changed),
            after, actor_from_payload()
        )
    db.commit()
    return jsonify(after)


@app.patch("/api/sessions/<int:session_id>/status")
def change_session_status(session_id):
    db = get_db()
    row = get_or_404(db, "sessions", session_id)
    data = request.get_json(silent=True) or {}
    target = (data.get("status") or "").strip()
    if target not in SESSION_STATUSES:
        api_error(f"无效状态：{target}")
    current = row["status"]
    if target == current:
        api_error("场次已是该状态")
    if target not in SESSION_TRANSITIONS.get(current, []):
        api_error(f"不允许从「{status_label('session', current)}」变更为「{status_label('session', target)}」")
    db.execute(
        "UPDATE sessions SET status=?, updated_at=? WHERE id=?", (target, now(), session_id)
    )
    after = row_to_dict(db.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
    record_history(
        db, "session", session_id, after["event_id"], "status_change",
        f"场次「{after['name']}」状态：{status_label('session', current)} → {status_label('session', target)}",
        after, actor_from_payload()
    )
    db.commit()
    return jsonify(after)


# ---------------------------------------------------------------------------
# 报名
# ---------------------------------------------------------------------------
@app.post("/api/events/<int:event_id>/registrations")
def create_registration(event_id):
    db = get_db()
    event = get_or_404(db, "events", event_id)
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        api_error("报名人姓名不能为空")
    session_id = data.get("session_id")
    if session_id:
        srow = db.execute(
            "SELECT * FROM sessions WHERE id=? AND event_id=?", (session_id, event_id)
        ).fetchone()
        if srow is None:
            api_error("所选场次不存在")
    ts = now()
    cur = db.execute(
        """INSERT INTO registrations (event_id, session_id, name, contact, org, note, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)""",
        (
            event_id,
            session_id or None,
            name,
            data.get("contact", "").strip(),
            data.get("org", "").strip(),
            data.get("note", "").strip(),
            ts,
            ts,
        ),
    )
    rid = cur.lastrowid
    row = row_to_dict(db.execute("SELECT * FROM registrations WHERE id=?", (rid,)).fetchone())
    sname = ""
    if session_id:
        sname = db.execute("SELECT name FROM sessions WHERE id=?", (session_id,)).fetchone()["name"]
    target_desc = f"场次「{sname}」" if sname else "活动整体"
    record_history(
        db, "registration", rid, event_id, "create",
        f"新增报名：{row['name']}（{target_desc}），状态：待确认", row, actor_from_payload()
    )
    db.commit()
    return jsonify(row), 201


@app.patch("/api/registrations/<int:registration_id>/status")
def change_registration_status(registration_id):
    db = get_db()
    row = get_or_404(db, "registrations", registration_id)
    data = request.get_json(silent=True) or {}
    target = (data.get("status") or "").strip()
    if target not in REGISTRATION_STATUSES:
        api_error(f"无效状态：{target}")
    current = row["status"]
    if target == current:
        api_error("报名已是该状态")
    if target not in REGISTRATION_TRANSITIONS.get(current, []):
        api_error(f"不允许从「{status_label('registration', current)}」变更为「{status_label('registration', target)}」")
    db.execute(
        "UPDATE registrations SET status=?, updated_at=? WHERE id=?", (target, now(), registration_id)
    )
    after = row_to_dict(db.execute("SELECT * FROM registrations WHERE id=?", (registration_id,)).fetchone())
    record_history(
        db, "registration", registration_id, after["event_id"], "status_change",
        f"报名「{after['name']}」状态：{status_label('registration', current)} → {status_label('registration', target)}",
        after, actor_from_payload()
    )
    db.commit()
    return jsonify(after)


# ---------------------------------------------------------------------------
# 素材
# ---------------------------------------------------------------------------
@app.post("/api/events/<int:event_id>/materials")
def create_material(event_id):
    db = get_db()
    get_or_404(db, "events", event_id)
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        api_error("素材名称不能为空")
    kind = (data.get("kind") or "doc").strip()
    if kind not in MATERIAL_KINDS:
        kind = "doc"
    session_id = data.get("session_id")
    if session_id:
        srow = db.execute(
            "SELECT * FROM sessions WHERE id=? AND event_id=?", (session_id, event_id)
        ).fetchone()
        if srow is None:
            session_id = None
    ts = now()
    cur = db.execute(
        """INSERT INTO materials (event_id, session_id, title, kind, url, note, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            event_id,
            session_id or None,
            title,
            kind,
            data.get("url", "").strip(),
            data.get("note", "").strip(),
            ts,
        ),
    )
    mid = cur.lastrowid
    row = row_to_dict(db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone())
    kind_label = {"doc": "文档", "image": "图片", "video": "视频", "link": "链接", "other": "其他"}[kind]
    record_history(
        db, "material", mid, event_id, "create",
        f"登记素材：{row['title']}（{kind_label}）", row, actor_from_payload()
    )
    db.commit()
    return jsonify(row), 201


# ---------------------------------------------------------------------------
# 审阅
# ---------------------------------------------------------------------------
@app.post("/api/events/<int:event_id>/reviews")
def create_review(event_id):
    db = get_db()
    get_or_404(db, "events", event_id)
    data = request.get_json(silent=True) or {}
    result = (data.get("result") or "changes").strip()
    if result not in REVIEW_RESULTS:
        api_error(f"无效审阅结论：{result}")
    content = (data.get("content") or "").strip()
    if not content:
        api_error("审阅意见不能为空")
    session_id = data.get("session_id")
    if session_id:
        srow = db.execute(
            "SELECT * FROM sessions WHERE id=? AND event_id=?", (session_id, event_id)
        ).fetchone()
        if srow is None:
            session_id = None
    ts = now()
    cur = db.execute(
        """INSERT INTO reviews (event_id, session_id, author, result, content, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            event_id,
            session_id or None,
            (data.get("author") or "").strip() or "协作员",
            result,
            content,
            ts,
        ),
    )
    vid = cur.lastrowid
    row = row_to_dict(db.execute("SELECT * FROM reviews WHERE id=?", (vid,)).fetchone())
    scope = "活动整体"
    if session_id:
        sname = db.execute("SELECT name FROM sessions WHERE id=?", (session_id,)).fetchone()
        if sname:
            scope = f"场次「{sname['name']}」"
    record_history(
        db, "review", vid, event_id, "create",
        f"新增审阅意见（{scope}），结论：{status_label('review', result)}", row, actor_from_payload()
    )
    db.commit()
    return jsonify(row), 201


# ---------------------------------------------------------------------------
# 历史记录
# ---------------------------------------------------------------------------
@app.get("/api/events/<int:event_id>/history")
def list_history(event_id):
    db = get_db()
    get_or_404(db, "events", event_id)
    entity_type = request.args.get("entity_type", "").strip()
    sql = "SELECT * FROM history WHERE event_id=?"
    params = [event_id]
    if entity_type in ("event", "session", "registration", "material", "review"):
        sql += " AND entity_type=?"
        params.append(entity_type)
    sql += " ORDER BY created_at DESC, id DESC"
    items = []
    for r in db.execute(sql, params).fetchall():
        item = row_to_dict(r)
        try:
            item["snapshot"] = json.loads(item.get("snapshot") or "{}")
        except json.JSONDecodeError:
            item["snapshot"] = {}
        items.append(item)
    return jsonify({"items": items})


@app.errorhandler(400)
@app.errorhandler(404)
def handle_error(err):
    return jsonify({"error": getattr(err, "description", str(err))}), err.code


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8131, debug=False)
