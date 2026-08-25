"""Standard-library HTTP API for the event archive platform.

Runs on port 8131 with no third-party dependencies. Routing is a small regex
table; each handler returns (status_code, body_dict). CORS is open so the Vite
dev server on :8230 can call it directly.
"""
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import db

PORT = 8131


class Route:
    def __init__(self, method, pattern, handler):
        self.method = method
        self.regex = re.compile("^" + pattern + "$")
        self.handler = handler


# ---------------------------------------------------------------------------
# Handlers -- each returns (status, payload)
# ---------------------------------------------------------------------------
def h_health(_req, _m, _body):
    return 200, {"ok": True, "service": "event-archive", "db": db.DB_PATH}


def h_list_events(req, _m, _body):
    qs = req.query
    events = db.list_events(status=qs.get("status"), q=qs.get("q"))
    return 200, {"items": events}


def h_create_event(_req, _m, body):
    return 201, db.create_event(body or {})


def h_get_event(_req, m, _body):
    ev = db.get_event(int(m.group("id")))
    return (200, ev) if ev else (404, {"error": "event not found"})


def h_update_event(_req, m, body):
    ev = db.update_event(int(m.group("id")), body or {})
    return (200, ev) if ev else (404, {"error": "event not found"})


def h_event_status(_req, m, body):
    try:
        ev = db.set_event_status(int(m.group("id")), (body or {}).get("status"))
    except ValueError as e:
        return 400, {"error": str(e)}
    return (200, ev) if ev else (404, {"error": "event not found"})


def h_create_session(_req, m, body):
    ev = db.create_session(int(m.group("id")), body or {})
    return (201, ev) if ev else (404, {"error": "event not found"})


def h_update_session(_req, m, body):
    try:
        ev = db.update_session(int(m.group("sid")), body or {})
    except ValueError as e:
        return 400, {"error": str(e)}
    return (200, ev) if ev else (404, {"error": "session not found"})


def h_delete_session(_req, m, _body):
    ev = db.delete_session(int(m.group("sid")))
    return (200, ev) if ev else (404, {"error": "session not found"})


def h_create_registration(_req, m, body):
    ev = db.create_registration(int(m.group("id")), body or {})
    return (201, ev) if ev else (404, {"error": "event not found"})


def h_registration_status(_req, m, body):
    try:
        ev = db.set_registration_status(int(m.group("rid")), (body or {}).get("status"))
    except ValueError as e:
        return 400, {"error": str(e)}
    return (200, ev) if ev else (404, {"error": "registration not found"})


def h_create_material(_req, m, body):
    ev = db.create_material(int(m.group("id")), body or {})
    return (201, ev) if ev else (404, {"error": "event not found"})


def h_delete_material(_req, m, _body):
    ev = db.delete_material(int(m.group("mid")))
    return (200, ev) if ev else (404, {"error": "material not found"})


def h_create_review(_req, m, body):
    ev = db.create_review(int(m.group("id")), body or {})
    return (201, ev) if ev else (404, {"error": "event not found"})


def h_list_versions(_req, m, _body):
    return 200, {"items": db.list_versions(int(m.group("id")))}


def h_get_version(_req, m, _body):
    v = db.get_version(int(m.group("vid")))
    return (200, v) if v else (404, {"error": "version not found"})


ROUTES = [
    Route("GET", r"/api/health", h_health),
    Route("GET", r"/api/events", h_list_events),
    Route("POST", r"/api/events", h_create_event),
    Route("GET", r"/api/events/(?P<id>\d+)", h_get_event),
    Route("PUT", r"/api/events/(?P<id>\d+)", h_update_event),
    Route("POST", r"/api/events/(?P<id>\d+)/status", h_event_status),
    Route("POST", r"/api/events/(?P<id>\d+)/sessions", h_create_session),
    Route("PUT", r"/api/sessions/(?P<sid>\d+)", h_update_session),
    Route("DELETE", r"/api/sessions/(?P<sid>\d+)", h_delete_session),
    Route("POST", r"/api/events/(?P<id>\d+)/registrations", h_create_registration),
    Route("POST", r"/api/registrations/(?P<rid>\d+)/status", h_registration_status),
    Route("POST", r"/api/events/(?P<id>\d+)/materials", h_create_material),
    Route("DELETE", r"/api/materials/(?P<mid>\d+)", h_delete_material),
    Route("POST", r"/api/events/(?P<id>\d+)/reviews", h_create_review),
    Route("GET", r"/api/events/(?P<id>\d+)/versions", h_list_versions),
    Route("GET", r"/api/versions/(?P<vid>\d+)", h_get_version),
]


class Handler(BaseHTTPRequestHandler):
    server_version = "EventArchive/1.0"

    # attributes populated per-request
    query = {}

    def log_message(self, fmt, *args):
        print("[api] " + (fmt % args))

    def _send(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _parse(self):
        from urllib.parse import urlparse, parse_qs

        parsed = urlparse(self.path)
        raw = parse_qs(parsed.query)
        self.query = {k: v[0] for k, v in raw.items()}
        return parsed.path

    def _body(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    def _dispatch(self, method):
        path = self._parse()
        body = self._body() if method in ("POST", "PUT") else None
        for route in ROUTES:
            if route.method != method:
                continue
            m = route.regex.match(path)
            if m:
                try:
                    status, payload = route.handler(self, m, body)
                except Exception as exc:  # keep the dev server alive on bugs
                    import traceback

                    traceback.print_exc()
                    status, payload = 500, {"error": str(exc)}
                self._send(status, payload)
                return
        self._send(404, {"error": "not found", "path": path})

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")


def main():
    db.init_db()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"[api] event-archive backend listening on http://0.0.0.0:{PORT}")
    print(f"[api] sqlite database: {db.DB_PATH}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[api] shutting down")
        server.shutdown()


if __name__ == "__main__":
    main()
