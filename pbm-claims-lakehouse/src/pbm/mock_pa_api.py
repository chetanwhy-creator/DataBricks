"""A small HTTP server that behaves like the PA system: token check, paging, and occasional errors.

Databricks Free Edition restricts outbound internet access, so the notebook starts this server on localhost.
The client code is the same for a real URL.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = "demo-token"


def as_known_on(records, moment):
    """What the system knew at that moment: later requests do not exist yet, later decisions are still PENDING."""
    known = []
    for r in records:
        if r["requested_at"] <= moment:
            open_case = r["decided_at"] is None or r["decided_at"] > moment
            known.append({**r, "status": "PENDING", "decided_at": None, "valid_to": None, "updated_at": r["requested_at"]} if open_case else r)
    return known


def start(data_path, moment="9999-12-31", unstable=True):
    """Returns (server, base_url). unstable=True answers some first attempts with 429 or 503."""
    with open(data_path, encoding="utf-8") as f:
        records = as_known_on(json.load(f), moment)
    failed_once = set()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body, headers=None):
            payload = json.dumps(body).encode()
            self.send_response(status)
            for name, value in {"Content-Type": "application/json", "Content-Length": str(len(payload)), **(headers or {})}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            url = urlparse(self.path)
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            if self.headers.get("Authorization") != f"Bearer {TOKEN}":
                return self.reply(401, {"error": "invalid token"})
            if url.path != "/v1/prior-authorizations":
                return self.reply(404, {"error": "unknown resource"})
            page, size = int(query.get("page", 1)), int(query.get("page_size", 10))
            if unstable and page in (2, 3) and page not in failed_once:
                failed_once.add(page)
                return self.reply(429, {"error": "slow down"}, {"Retry-After": "0"}) if page == 2 else self.reply(503, {"error": "maintenance"})
            found = [r for r in records if r["updated_at"] >= query.get("updated_since", "")]
            items = found[(page - 1) * size: page * size]
            return self.reply(200, {"total": len(found), "items": items, "next_page": page + 1 if page * size < len(found) else None})

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"
