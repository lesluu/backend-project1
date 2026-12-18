import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/report":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length) or b"{}")
        tickets = data.get("tickets", [])
        total = len(tickets)
        open_n = sum(1 for t in tickets if t.get("status") == "open")
        self._send(200, {"total": total, "open": open_n, "closed": total - open_n})

    def log_message(self, fmt, *args):
        print("[reports]", fmt % args, flush=True)


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8001), Handler).serve_forever()