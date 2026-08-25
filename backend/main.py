from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import json

from database import get_db, init_db, now, add_history

app = FastAPI(title="活动档案协作平台 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


def row_to_dict(row):
    return dict(row) if row else None


# ---------- Events ----------

class EventCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    owner: Optional[str] = ""


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    status: Optional[str] = None


@app.get("/api/events")
def list_events(status: Optional[str] = None, keyword: Optional[str] = None):
    db = get_db()
    sql = "SELECT * FROM events WHERE 1=1"
    params = []
    if status:
        sql += " AND status = ?"
        params.append(status)
    if keyword:
        sql += " AND (title LIKE ? OR description LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    sql += " ORDER BY updated_at DESC"
    rows = db.execute(sql, params).fetchall()
    db.close()
    return [row_to_dict(r) for r in rows]


@app.post("/api/events")
def create_event(data: EventCreate):
    db = get_db()
    ts = now()
    cur = db.execute(
        "INSERT INTO events (title, description, owner, status, created_at, updated_at) VALUES (?, ?, ?, 'draft', ?, ?)",
        (data.title, data.description or "", data.owner or "", ts, ts),
    )
    event_id = cur.lastrowid
    event = row_to_dict(db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone())
    add_history(db, event_id, "event", event_id, "create", event, data.owner or "")
    db.close()
    return event


@app.get("/api/events/{event_id}")
def get_event(event_id: int):
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if not event:
        db.close()
        raise HTTPException(status_code=404, detail="活动不存在")
    result = row_to_dict(event)
    result["sessions"] = [row_to_dict(r) for r in db.execute(
        "SELECT * FROM sessions WHERE event_id = ? ORDER BY start_time ASC, id ASC", (event_id,)
    ).fetchall()]
    result["materials"] = [row_to_dict(r) for r in db.execute(
        "SELECT * FROM materials WHERE event_id = ? ORDER BY created_at DESC", (event_id,)
    ).fetchall()]
    result["reviews"] = [row_to_dict(r) for r in db.execute(
        "SELECT * FROM reviews WHERE event_id = ? ORDER BY created_at DESC", (event_id,)
    ).fetchall()]
    db.close()
    return result


@app.put("/api/events/{event_id}")
def update_event(event_id: int, data: EventUpdate):
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if not event:
        db.close()
        raise HTTPException(status_code=404, detail="活动不存在")
    old = row_to_dict(event)
    fields = []
    values = []
    for k in ["title", "description", "owner", "status"]:
        v = getattr(data, k)
        if v is not None:
            fields.append(f"{k} = ?")
            values.append(v)
    if fields:
        fields.append("updated_at = ?")
        values.append(now())
        values.append(event_id)
        db.execute(f"UPDATE events SET {', '.join(fields)} WHERE id = ?", values)
        db.commit()
    new_event = row_to_dict(db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone())
    changed = {k: new_event[k] for k in new_event if old.get(k) != new_event[k]}
    if changed:
        add_history(db, event_id, "event", event_id, "update", {"changes": changed, "before": old}, data.owner or "")
    db.close()
    return new_event


# ---------- Sessions ----------

class SessionCreate(BaseModel):
    event_id: int
    name: str
    start_time: Optional[str] = ""
    end_time: Optional[str] = ""
    location: Optional[str] = ""
    capacity: Optional[int] = 0


class SessionUpdate(BaseModel):
    name: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = None
    capacity: Optional[int] = None
    status: Optional[str] = None


@app.get("/api/sessions/{session_id}")
def get_session(session_id: int):
    db = get_db()
    s = db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if not s:
        db.close()
        raise HTTPException(status_code=404, detail="场次不存在")
    result = row_to_dict(s)
    result["registrations"] = [row_to_dict(r) for r in db.execute(
        "SELECT * FROM registrations WHERE session_id = ? ORDER BY created_at DESC", (session_id,)
    ).fetchall()]
    db.close()
    return result


@app.post("/api/sessions")
def create_session(data: SessionCreate):
    db = get_db()
    event = db.execute("SELECT id FROM events WHERE id = ?", (data.event_id,)).fetchone()
    if not event:
        db.close()
        raise HTTPException(status_code=404, detail="活动不存在")
    ts = now()
    cur = db.execute(
        """INSERT INTO sessions (event_id, name, start_time, end_time, location, capacity, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, 'planning', ?, ?)""",
        (data.event_id, data.name, data.start_time or "", data.end_time or "",
         data.location or "", data.capacity or 0, ts, ts),
    )
    sid = cur.lastrowid
    s = row_to_dict(db.execute("SELECT * FROM sessions WHERE id = ?", (sid,)).fetchone())
    add_history(db, data.event_id, "session", sid, "create", s)
    db.close()
    return s


@app.put("/api/sessions/{session_id}")
def update_session(session_id: int, data: SessionUpdate):
    db = get_db()
    s = db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if not s:
        db.close()
        raise HTTPException(status_code=404, detail="场次不存在")
    old = row_to_dict(s)
    fields = []
    values = []
    for k in ["name", "start_time", "end_time", "location", "capacity", "status"]:
        v = getattr(data, k)
        if v is not None:
            fields.append(f"{k} = ?")
            values.append(v)
    if fields:
        fields.append("updated_at = ?")
        values.append(now())
        values.append(session_id)
        db.execute(f"UPDATE sessions SET {', '.join(fields)} WHERE id = ?", values)
        db.commit()
    new_s = row_to_dict(db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone())
    changed = {k: new_s[k] for k in new_s if old.get(k) != new_s[k]}
    if changed:
        add_history(db, old["event_id"], "session", session_id, "update", {"changes": changed, "before": old})
    db.close()
    return new_s


@app.delete("/api/sessions/{session_id}")
def delete_session(session_id: int):
    db = get_db()
    s = db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if not s:
        db.close()
        raise HTTPException(status_code=404, detail="场次不存在")
    event_id = s["event_id"]
    old = row_to_dict(s)
    db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    db.commit()
    add_history(db, event_id, "session", session_id, "delete", old)
    db.close()
    return {"ok": True}


# ---------- Registrations ----------

class RegistrationCreate(BaseModel):
    session_id: int
    name: str
    phone: Optional[str] = ""
    email: Optional[str] = ""
    company: Optional[str] = ""
    note: Optional[str] = ""


class RegistrationUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    note: Optional[str] = None
    status: Optional[str] = None


@app.post("/api/registrations")
def create_registration(data: RegistrationCreate):
    db = get_db()
    s = db.execute("SELECT id, event_id FROM sessions WHERE id = ?", (data.session_id,)).fetchone()
    if not s:
        db.close()
        raise HTTPException(status_code=404, detail="场次不存在")
    ts = now()
    cur = db.execute(
        """INSERT INTO registrations (session_id, name, phone, email, company, note, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)""",
        (data.session_id, data.name, data.phone or "", data.email or "",
         data.company or "", data.note or "", ts, ts),
    )
    rid = cur.lastrowid
    r = row_to_dict(db.execute("SELECT * FROM registrations WHERE id = ?", (rid,)).fetchone())
    add_history(db, s["event_id"], "registration", rid, "create", r)
    db.close()
    return r


@app.put("/api/registrations/{reg_id}")
def update_registration(reg_id: int, data: RegistrationUpdate):
    db = get_db()
    r = db.execute(
        """SELECT r.*, s.event_id FROM registrations r
           JOIN sessions s ON r.session_id = s.id WHERE r.id = ?""", (reg_id,)
    ).fetchone()
    if not r:
        db.close()
        raise HTTPException(status_code=404, detail="报名不存在")
    old = row_to_dict(r)
    fields = []
    values = []
    for k in ["name", "phone", "email", "company", "note", "status"]:
        v = getattr(data, k)
        if v is not None:
            fields.append(f"{k} = ?")
            values.append(v)
    if fields:
        fields.append("updated_at = ?")
        values.append(now())
        values.append(reg_id)
        db.execute(f"UPDATE registrations SET {', '.join(fields)} WHERE id = ?", values)
        db.commit()
    new_r = row_to_dict(db.execute("SELECT * FROM registrations WHERE id = ?", (reg_id,)).fetchone())
    changed = {k: new_r[k] for k in new_r if old.get(k) != new_r[k]}
    if changed:
        add_history(db, old["event_id"], "registration", reg_id, "update", {"changes": changed, "before": old})
    db.close()
    return new_r


@app.delete("/api/registrations/{reg_id}")
def delete_registration(reg_id: int):
    db = get_db()
    r = db.execute(
        """SELECT r.*, s.event_id FROM registrations r
           JOIN sessions s ON r.session_id = s.id WHERE r.id = ?""", (reg_id,)
    ).fetchone()
    if not r:
        db.close()
        raise HTTPException(status_code=404, detail="报名不存在")
    event_id = r["event_id"]
    old = row_to_dict(r)
    db.execute("DELETE FROM registrations WHERE id = ?", (reg_id,))
    db.commit()
    add_history(db, event_id, "registration", reg_id, "delete", old)
    db.close()
    return {"ok": True}


# ---------- Materials ----------

class MaterialCreate(BaseModel):
    event_id: int
    session_id: Optional[int] = None
    title: str
    url: Optional[str] = ""
    kind: Optional[str] = "file"
    note: Optional[str] = ""


@app.post("/api/materials")
def create_material(data: MaterialCreate):
    db = get_db()
    event = db.execute("SELECT id FROM events WHERE id = ?", (data.event_id,)).fetchone()
    if not event:
        db.close()
        raise HTTPException(status_code=404, detail="活动不存在")
    ts = now()
    cur = db.execute(
        """INSERT INTO materials (event_id, session_id, title, url, kind, note, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (data.event_id, data.session_id, data.title, data.url or "",
         data.kind or "file", data.note or "", ts),
    )
    mid = cur.lastrowid
    m = row_to_dict(db.execute("SELECT * FROM materials WHERE id = ?", (mid,)).fetchone())
    add_history(db, data.event_id, "material", mid, "create", m)
    db.close()
    return m


@app.delete("/api/materials/{material_id}")
def delete_material(material_id: int):
    db = get_db()
    m = db.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
    if not m:
        db.close()
        raise HTTPException(status_code=404, detail="素材不存在")
    event_id = m["event_id"]
    old = row_to_dict(m)
    db.execute("DELETE FROM materials WHERE id = ?", (material_id,))
    db.commit()
    add_history(db, event_id, "material", material_id, "delete", old)
    db.close()
    return {"ok": True}


# ---------- Reviews ----------

class ReviewCreate(BaseModel):
    event_id: int
    session_id: Optional[int] = None
    author: Optional[str] = ""
    content: str
    result: Optional[str] = "comment"


@app.post("/api/reviews")
def create_review(data: ReviewCreate):
    db = get_db()
    event = db.execute("SELECT id FROM events WHERE id = ?", (data.event_id,)).fetchone()
    if not event:
        db.close()
        raise HTTPException(status_code=404, detail="活动不存在")
    ts = now()
    cur = db.execute(
        """INSERT INTO reviews (event_id, session_id, author, content, result, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (data.event_id, data.session_id, data.author or "", data.content,
         data.result or "comment", ts),
    )
    rid = cur.lastrowid
    r = row_to_dict(db.execute("SELECT * FROM reviews WHERE id = ?", (rid,)).fetchone())
    add_history(db, data.event_id, "review", rid, "create", r, data.author or "")
    db.close()
    return r


# ---------- History ----------

@app.get("/api/events/{event_id}/history")
def get_history(event_id: int):
    db = get_db()
    rows = db.execute(
        "SELECT * FROM history WHERE event_id = ? ORDER BY created_at DESC, id DESC",
        (event_id,),
    ).fetchall()
    result = []
    for r in rows:
        d = row_to_dict(r)
        try:
            d["snapshot"] = json.loads(d["snapshot"])
        except Exception:
            pass
        result.append(d)
    db.close()
    return result


@app.get("/api/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8131)
