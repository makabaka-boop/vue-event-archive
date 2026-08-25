# -*- coding: utf-8 -*-
"""活动档案协作平台后端：stdlib http.server + sqlite3，监听 8131。"""
import json
import os
import re
import sqlite3
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data.db")
PORT = 8131

EVENT_STATUS = ["draft", "published", "archived"]
SESSION_STATUS = ["scheduled", "open", "finished", "cancelled"]
REG_STATUS = ["pending", "confirmed", "cancelled"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    owner TEXT DEFAULT '',
    location TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER NOT NULL REFERENCES events(id),
    name TEXT NOT NULL,
    start_time TEXT DEFAULT '',
    end_time TEXT DEFAULT '',
    location TEXT DEFAULT '',
    capacity INTEGER DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'scheduled',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS registrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES sessions(id),
    name TEXT NOT NULL,
    contact TEXT DEFAULT '',
    note TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER NOT NULL REFERENCES events(id),
    title TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'link',
    url TEXT DEFAULT '',
    content TEXT DEFAULT '',
    uploader TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_type TEXT NOT NULL,
    target_id INTEGER NOT NULL,
    reviewer TEXT DEFAULT '',
    result TEXT NOT NULL DEFAULT 'comment',
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    summary TEXT DEFAULT '',
    snapshot TEXT DEFAULT '{}',
    created_at TEXT NOT NULL
);
"""


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def rows(cur):
    return [dict(r) for r in cur.fetchall()]


def log_history(conn, entity_type, entity_id, action, summary, snapshot):
    conn.execute(
        "INSERT INTO history (entity_type, entity_id, action, summary, snapshot, created_at) VALUES (?,?,?,?,?,?)",
        (entity_type, entity_id, action, summary, json.dumps(snapshot, ensure_ascii=False), now()),
    )


def snapshot_of(conn, table, row_id):
    cur = conn.execute(f"SELECT * FROM {table} WHERE id=?", (row_id,))
    row = cur.fetchone()
    return dict(row) if row else {}


class Handler(BaseHTTPRequestHandler):
    server_version = "EventArchive/1.0"

    # ---------- helpers ----------
    def _send(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PATCH,DELETE,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    def _not_found(self, msg="资源不存在"):
        self._send(404, {"error": msg})

    def _bad(self, msg):
        self._send(400, {"error": msg})

    def log_message(self, fmt, *args):
        pass

    def _parsed(self):
        # http.server 按 latin-1 解码请求行，这里还原原始字节再按 utf-8 解码，兼容未编码的中文 URL
        raw = self.path.encode("latin-1", "ignore").decode("utf-8", "ignore")
        return urlparse(raw)

    def do_OPTIONS(self):
        self._send(200, {})

    # ---------- routing ----------
    def do_GET(self):
        parsed = self._parsed()
        path, qs = parsed.path, parse_qs(parsed.query)
        q = lambda k, d="": qs.get(k, [d])[0]
        conn = get_db()
        try:
            m = re.fullmatch(r"/api/events", path)
            if m:
                sql, params = "SELECT * FROM events WHERE 1=1", []
                if q("status"):
                    sql += " AND status=?"; params.append(q("status"))
                if q("keyword"):
                    sql += " AND (title LIKE ? OR description LIKE ?)"
                    params += [f"%{q('keyword')}%", f"%{q('keyword')}%"]
                sql += " ORDER BY updated_at DESC, id DESC"
                return self._send(200, rows(conn.execute(sql, params)))

            m = re.fullmatch(r"/api/events/(\d+)", path)
            if m:
                eid = int(m.group(1))
                ev = conn.execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone()
                if not ev:
                    return self._not_found("活动不存在")
                data = dict(ev)
                data["sessions"] = rows(conn.execute(
                    "SELECT * FROM sessions WHERE event_id=? ORDER BY start_time, id", (eid,)))
                data["materials"] = rows(conn.execute(
                    "SELECT * FROM materials WHERE event_id=? ORDER BY id DESC", (eid,)))
                return self._send(200, data)

            m = re.fullmatch(r"/api/sessions/(\d+)/registrations", path)
            if m:
                sid = int(m.group(1))
                sql, params = "SELECT * FROM registrations WHERE session_id=?", [sid]
                if q("status"):
                    sql += " AND status=?"; params.append(q("status"))
                sql += " ORDER BY id DESC"
                return self._send(200, rows(conn.execute(sql, params)))

            m = re.fullmatch(r"/api/reviews", path)
            if m:
                sql, params = "SELECT * FROM reviews WHERE 1=1", []
                if q("target_type"):
                    sql += " AND target_type=?"; params.append(q("target_type"))
                if q("target_id"):
                    sql += " AND target_id=?"; params.append(q("target_id"))
                sql += " ORDER BY id DESC"
                return self._send(200, rows(conn.execute(sql, params)))

            m = re.fullmatch(r"/api/history", path)
            if m:
                sql, params = "SELECT * FROM history WHERE 1=1", []
                if q("entity_type"):
                    sql += " AND entity_type=?"; params.append(q("entity_type"))
                if q("entity_id"):
                    sql += " AND entity_id=?"; params.append(q("entity_id"))
                sql += " ORDER BY id DESC LIMIT 200"
                result = rows(conn.execute(sql, params))
                for r in result:
                    r["snapshot"] = json.loads(r["snapshot"] or "{}")
                return self._send(200, result)

            m = re.fullmatch(r"/api/events/(\d+)/history", path)
            if m:
                eid = int(m.group(1))
                # 活动本身 + 其下属场次/报名的历史
                sids = [r["id"] for r in conn.execute("SELECT id FROM sessions WHERE event_id=?", (eid,))]
                cond = "(entity_type='event' AND entity_id=?) OR (entity_type='review' AND entity_id=?) "
                params = [eid, eid]
                if sids:
                    ph = ",".join("?" * len(sids))
                    cond += f"OR (entity_type='session' AND entity_id IN ({ph})) OR (entity_type='session_review' AND entity_id IN ({ph}))"
                    params += sids + sids
                    reg_sids = sids
                    cond += f" OR (entity_type='registration' AND entity_id IN (SELECT id FROM registrations WHERE session_id IN ({ph})))"
                    params += reg_sids
                result = rows(conn.execute(
                    f"SELECT * FROM history WHERE {cond} ORDER BY id DESC LIMIT 300", params))
                for r in result:
                    r["snapshot"] = json.loads(r["snapshot"] or "{}")
                return self._send(200, result)

            self._not_found()
        finally:
            conn.close()

    def do_POST(self):
        parsed = self._parsed()
        path = parsed.path
        data = self._body()
        conn = get_db()
        try:
            if path == "/api/events":
                title = (data.get("title") or "").strip()
                if not title:
                    return self._bad("标题不能为空")
                t = now()
                cur = conn.execute(
                    "INSERT INTO events (title, description, owner, location, status, created_at, updated_at) VALUES (?,?,?,?,'draft',?,?)",
                    (title, data.get("description", ""), data.get("owner", ""), data.get("location", ""), t, t))
                eid = cur.lastrowid
                log_history(conn, "event", eid, "create", f"创建活动「{title}」", snapshot_of(conn, "events", eid))
                conn.commit()
                return self._send(201, snapshot_of(conn, "events", eid))

            m = re.fullmatch(r"/api/events/(\d+)/status", path)
            if m:
                eid = int(m.group(1))
                status = data.get("status")
                if status not in EVENT_STATUS:
                    return self._bad("非法状态")
                ev = conn.execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone()
                if not ev:
                    return self._not_found("活动不存在")
                conn.execute("UPDATE events SET status=?, updated_at=? WHERE id=?", (status, now(), eid))
                log_history(conn, "event", eid, "status",
                            f"活动状态 {ev['status']} → {status}", snapshot_of(conn, "events", eid))
                conn.commit()
                return self._send(200, snapshot_of(conn, "events", eid))

            m = re.fullmatch(r"/api/events/(\d+)/sessions", path)
            if m:
                eid = int(m.group(1))
                if not conn.execute("SELECT id FROM events WHERE id=?", (eid,)).fetchone():
                    return self._not_found("活动不存在")
                name = (data.get("name") or "").strip()
                if not name:
                    return self._bad("场次名称不能为空")
                t = now()
                cur = conn.execute(
                    "INSERT INTO sessions (event_id, name, start_time, end_time, location, capacity, status, created_at, updated_at) VALUES (?,?,?,?,?,?,'scheduled',?,?)",
                    (eid, name, data.get("start_time", ""), data.get("end_time", ""),
                     data.get("location", ""), int(data.get("capacity") or 0), t, t))
                sid = cur.lastrowid
                log_history(conn, "session", sid, "create", f"新增场次「{name}」", snapshot_of(conn, "sessions", sid))
                conn.commit()
                return self._send(201, snapshot_of(conn, "sessions", sid))

            m = re.fullmatch(r"/api/sessions/(\d+)/status", path)
            if m:
                sid = int(m.group(1))
                status = data.get("status")
                if status not in SESSION_STATUS:
                    return self._bad("非法状态")
                s = conn.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
                if not s:
                    return self._not_found("场次不存在")
                conn.execute("UPDATE sessions SET status=?, updated_at=? WHERE id=?", (status, now(), sid))
                log_history(conn, "session", sid, "status",
                            f"场次「{s['name']}」状态 {s['status']} → {status}", snapshot_of(conn, "sessions", sid))
                conn.commit()
                return self._send(200, snapshot_of(conn, "sessions", sid))

            m = re.fullmatch(r"/api/sessions/(\d+)/registrations", path)
            if m:
                sid = int(m.group(1))
                if not conn.execute("SELECT id FROM sessions WHERE id=?", (sid,)).fetchone():
                    return self._not_found("场次不存在")
                name = (data.get("name") or "").strip()
                if not name:
                    return self._bad("报名人姓名不能为空")
                t = now()
                cur = conn.execute(
                    "INSERT INTO registrations (session_id, name, contact, note, status, created_at, updated_at) VALUES (?,?,?,?,'pending',?,?)",
                    (sid, name, data.get("contact", ""), data.get("note", ""), t, t))
                rid = cur.lastrowid
                log_history(conn, "registration", rid, "create",
                            f"收到报名：{name}", snapshot_of(conn, "registrations", rid))
                conn.commit()
                return self._send(201, snapshot_of(conn, "registrations", rid))

            m = re.fullmatch(r"/api/events/(\d+)/materials", path)
            if m:
                eid = int(m.group(1))
                if not conn.execute("SELECT id FROM events WHERE id=?", (eid,)).fetchone():
                    return self._not_found("活动不存在")
                title = (data.get("title") or "").strip()
                if not title:
                    return self._bad("素材标题不能为空")
                kind = data.get("kind") if data.get("kind") in ("link", "file", "text") else "link"
                cur = conn.execute(
                    "INSERT INTO materials (event_id, title, kind, url, content, uploader, created_at) VALUES (?,?,?,?,?,?,?)",
                    (eid, title, kind, data.get("url", ""), data.get("content", ""), data.get("uploader", ""), now()))
                mid = cur.lastrowid
                log_history(conn, "event", eid, "material", f"登记素材「{title}」",
                            snapshot_of(conn, "materials", mid))
                conn.commit()
                return self._send(201, snapshot_of(conn, "materials", mid))

            if path == "/api/reviews":
                target_type = data.get("target_type")
                target_id = int(data.get("target_id") or 0)
                content = (data.get("content") or "").strip()
                if target_type not in ("event", "session"):
                    return self._bad("审阅对象类型非法")
                table = "events" if target_type == "event" else "sessions"
                if not conn.execute(f"SELECT id FROM {table} WHERE id=?", (target_id,)).fetchone():
                    return self._not_found("审阅对象不存在")
                if not content:
                    return self._bad("审阅意见不能为空")
                result = data.get("result") if data.get("result") in ("approve", "changes", "reject", "comment") else "comment"
                cur = conn.execute(
                    "INSERT INTO reviews (target_type, target_id, reviewer, result, content, created_at) VALUES (?,?,?,?,?,?)",
                    (target_type, target_id, data.get("reviewer", ""), result, content, now()))
                rid = cur.lastrowid
                entity = "event" if target_type == "event" else "session_review"
                log_history(conn, entity, target_id, "review",
                            f"审阅意见（{result}）：{content[:50]}", snapshot_of(conn, "reviews", rid))
                conn.commit()
                return self._send(201, snapshot_of(conn, "reviews", rid))

            self._not_found()
        finally:
            conn.close()

    def do_PATCH(self):
        parsed = self._parsed()
        path = parsed.path
        data = self._body()
        conn = get_db()
        try:
            m = re.fullmatch(r"/api/events/(\d+)", path)
            if m:
                eid = int(m.group(1))
                ev = conn.execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone()
                if not ev:
                    return self._not_found("活动不存在")
                fields = {k: data[k] for k in ("title", "description", "owner", "location") if k in data}
                if fields:
                    sets = ", ".join(f"{k}=?" for k in fields)
                    conn.execute(f"UPDATE events SET {sets}, updated_at=? WHERE id=?",
                                 (*fields.values(), now(), eid))
                    log_history(conn, "event", eid, "update",
                                "更新活动信息：" + "、".join(fields.keys()), snapshot_of(conn, "events", eid))
                    conn.commit()
                return self._send(200, snapshot_of(conn, "events", eid))

            m = re.fullmatch(r"/api/sessions/(\d+)", path)
            if m:
                sid = int(m.group(1))
                s = conn.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
                if not s:
                    return self._not_found("场次不存在")
                fields = {k: data[k] for k in ("name", "start_time", "end_time", "location") if k in data}
                if "capacity" in data:
                    fields["capacity"] = int(data["capacity"] or 0)
                if fields:
                    sets = ", ".join(f"{k}=?" for k in fields)
                    conn.execute(f"UPDATE sessions SET {sets}, updated_at=? WHERE id=?",
                                 (*fields.values(), now(), sid))
                    log_history(conn, "session", sid, "update",
                                f"更新场次「{fields.get('name', s['name'])}」信息", snapshot_of(conn, "sessions", sid))
                    conn.commit()
                return self._send(200, snapshot_of(conn, "sessions", sid))

            m = re.fullmatch(r"/api/registrations/(\d+)/status", path)
            if m:
                rid = int(m.group(1))
                status = data.get("status")
                if status not in REG_STATUS:
                    return self._bad("非法状态")
                r = conn.execute("SELECT * FROM registrations WHERE id=?", (rid,)).fetchone()
                if not r:
                    return self._not_found("报名不存在")
                conn.execute("UPDATE registrations SET status=?, updated_at=? WHERE id=?", (status, now(), rid))
                log_history(conn, "registration", rid, "status",
                            f"报名（{r['name']}）状态 {r['status']} → {status}",
                            snapshot_of(conn, "registrations", rid))
                conn.commit()
                return self._send(200, snapshot_of(conn, "registrations", rid))

            self._not_found()
        finally:
            conn.close()


def main():
    init_db()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"API server listening on http://localhost:{PORT}, db: {DB_PATH}")
    server.serve_forever()


if __name__ == "__main__":
    main()
