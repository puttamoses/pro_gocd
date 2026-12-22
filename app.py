import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
ROUTES = {"/": ("index.html", "text/html"), "/questions": ("questions.json", "application/json")}

def respond(path):
    path = path.split("?")[0]
    if path == "/health":
        return 200, "text/plain", b"ok"
    if path in ROUTES:
        name, kind = ROUTES[path]
        return 200, kind, (ROOT / name).read_bytes()
    return 404, "text/plain", b"not found"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        code, kind, body = respond(self.path)
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    ThreadingHTTPServer((os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", 8000))), Handler).serve_forever()
