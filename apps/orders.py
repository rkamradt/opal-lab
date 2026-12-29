"""Dummy orders service. It enforces OPA's answers and holds no access rules of its own."""
import json
import os
import sqlite3
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OPA = os.environ.get("OPA_URL", "http://127.0.0.1:8181")
db = sqlite3.connect(":memory:", check_same_thread=False)
db.row_factory = sqlite3.Row
db.execute("""CREATE TABLE orders (id INTEGER PRIMARY KEY, item TEXT, status TEXT, price REAL,
              created_by TEXT NOT NULL, employer_id TEXT NOT NULL)""")
db.executemany("INSERT INTO orders (item, status, price, created_by, employer_id) VALUES (?,?,?,?,?)", [
    ("anvil", "open", 100, "alice", "acme"),
    ("rocket skates", "shipped", 250, "bob", "acme"),
    ("globe", "open", 40, "carol", "globex"),
])
lock = threading.Lock()


def row_filter(user):
    """Ask OPA which rows this user may touch, as a SQL condition."""
    request = urllib.request.Request(
        f"{OPA}/v1/compile/orders/include",
        json.dumps({"input": {"user": {"sub": user}}}).encode(),
        {"Content-Type": "application/json", "Accept": "application/vnd.opa.sql.sqlite+json"})
    result = json.load(urllib.request.urlopen(request, timeout=2)).get("result") or {}
    query = (result.get("query") or "").strip()
    if not query.startswith("WHERE "):
        return "1 = 0"  # nothing usable came back: show no rows
    return f"({query.removeprefix('WHERE ')})"


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def visible(self, row):
        fields = self.headers.get("x-visible-fields", "").split(",")
        return {name: row[name] for name in row.keys() if name in fields}

    def handle_request(self):
        path = self.path.split("?")[0]
        if path == "/health":
            return self.send(200, "ok")
        user = self.headers.get("x-user-id")
        if not user:
            return self.send(403, {"error": "no identity from the proxy"})
        parts = path.strip("/").split("/")
        if parts[0] != "orders" or len(parts) > 2:
            return self.send(404, {"error": "not found"})
        with lock, db:
            if self.command == "POST" and len(parts) == 1:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                new = db.execute(
                    "INSERT INTO orders (item, status, price, created_by, employer_id) VALUES (?,?,?,?,?)",
                    (body["item"], "open", body.get("price", 0), user, self.headers["x-employer-id"]))
                row = db.execute("SELECT * FROM orders WHERE id = ?", (new.lastrowid,)).fetchone()
                return self.send(201, self.visible(row))
            allowed = row_filter(user)
            if self.command == "GET" and len(parts) == 1:
                rows = db.execute(f"SELECT * FROM orders WHERE {allowed} ORDER BY id").fetchall()
                return self.send(200, [self.visible(row) for row in rows])
            if len(parts) == 2:
                row = db.execute(f"SELECT * FROM orders WHERE {allowed} AND id = ?", (parts[1],)).fetchone()
                if row is None:
                    return self.send(404, {"error": "not found"})
                if self.command == "GET":
                    return self.send(200, self.visible(row))
                if self.command == "DELETE":
                    db.execute(f"DELETE FROM orders WHERE {allowed} AND id = ?", (parts[1],))
                    return self.send(200, {"deleted": row["id"]})
        self.send(405, {"error": "method not allowed"})

    def safely(self):
        try:
            self.handle_request()
        except OSError as error:  # OPA did not answer: refuse, never guess
            self.send(503, {"error": f"authorization unavailable: {error}"})

    do_GET = do_POST = do_DELETE = do_PUT = safely


ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
