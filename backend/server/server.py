"""Dean of Students Impact Dashboard server for local development and Render deployment."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from http.cookies import SimpleCookie
from urllib.parse import urlparse
import json, os, secrets, socket

ROOT = Path(__file__).resolve().parents[2] / "frontend"
os.chdir(ROOT)
SESSIONS = set()
DEMO_EMAIL = "staff@umbc.edu"
DEMO_PASSWORD = "Retriever2026!"

class Handler(SimpleHTTPRequestHandler):
    def _json(self, status, payload, cookie=None):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if cookie: self.send_header("Set-Cookie", cookie)
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.end_headers(); self.wfile.write(body)

    def _session(self):
        cookie = SimpleCookie(self.headers.get("Cookie"))
        sid = cookie.get("retriever_session")
        return sid.value if sid and sid.value in SESSIONS else None


    def end_headers(self):
        # Avoid stale JS/CSS while iterating on the local CMSC 447 prototype.
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        super().end_headers()
    def do_GET(self):
        path=urlparse(self.path).path
        if path == "/api/session":
            return self._json(200, {"authenticated": bool(self._session())})
        return super().do_GET()

    def do_POST(self):
        path=urlparse(self.path).path
        length=int(self.headers.get("Content-Length",0)); raw=self.rfile.read(length)
        try: data=json.loads(raw or b"{}")
        except Exception: return self._json(400,{"ok":False,"message":"Invalid request."})
        if path == "/api/login":
            if data.get("email","").strip().lower()==DEMO_EMAIL and data.get("password")==DEMO_PASSWORD:
                sid=secrets.token_urlsafe(24); SESSIONS.add(sid)
                return self._json(200,{"ok":True},f"retriever_session={sid}; Path=/; HttpOnly; SameSite=Lax")
            return self._json(401,{"ok":False,"message":"Invalid email or password."})
        if path == "/api/logout":
            sid=self._session()
            if sid: SESSIONS.discard(sid)
            return self._json(200,{"ok":True},"retriever_session=; Path=/; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; HttpOnly; SameSite=Lax")
        return self._json(404,{"ok":False})


def get_port():
    # Render provides PORT. Locally, use 8000 unless the user overrides it.
    try:
        return int(os.environ.get("PORT", "8000"))
    except ValueError:
        return 8000

if __name__ == "__main__":
    port=get_port()
    host="0.0.0.0"
    print("="*58)
    print("Dean of Students Impact Dashboard server is running")
    print(f"Local URL: http://127.0.0.1:{port}")
    print(f"Demo login: {DEMO_EMAIL} / {DEMO_PASSWORD}")
    print("Press Ctrl+C to stop the server.")
    print("="*58)
    ThreadingHTTPServer((host,port),Handler).serve_forever()
