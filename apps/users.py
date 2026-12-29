"""Dummy users service: knows which employer each user belongs to.

When a mapping changes, it tells the OPAL server, which tells every sidecar.
"""
import json
import os
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OPAL = os.environ.get("OPAL_SERVER_URL", "http://opal-server:7002")
SELF = os.environ.get("SELF_URL", "http://users.authz-system:8080")
employers = {"alice": "acme", "bob": "acme", "carol": "globex"}  # dave has none
lock = threading.Lock()


def notify():
    body = {
        "reason": "employer map changed",
        "entries": [{
            "url": f"{SELF}/employer-map",
            "topics": ["user_employers"],
            "dst_path": "/user_employers",
        }],
    }
    request = urllib.request.Request(
        f"{OPAL}/data/config", json.dumps(body).encode(), {"Content-Type": "application/json"})
    urllib.request.urlopen(request, timeout=5).read()


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/employer-map":
            with lock:
                self.send(200, dict(employers))
        elif self.path == "/health":
            self.send(200, "ok")
        else:
            self.send(404, {"error": "not found"})

    def change(self, employer):
        user = self.path.removeprefix("/users/")
        with lock:
            employers.pop(user, None)
            if employer:
                employers[user] = employer
        try:
            notify()
        except OSError as error:
            # A real service must retry this. The 5-minute refresh is the safety net here.
            self.send(502, {"saved": True, "notified": False, "error": str(error)})
            return
        self.send(200, {"saved": True, "notified": True})

    def do_PUT(self):
        length = int(self.headers.get("Content-Length", 0))
        self.change(json.loads(self.rfile.read(length))["employer"])

    def do_DELETE(self):
        self.change(None)


ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
