"""Shows page.html on this computer only and saves the clicks. Started by START.bat. Standard library only.

Clicks go to clicks_first.json or clicks_second.json next to this file, after every click, through a temporary file."""
import http.server
import json
import os
import pathlib
import re
import sys
import threading
import webbrowser

HERE, PORT = pathlib.Path(__file__).resolve().parent, int(os.environ.get("PORT", 8765))
TYPES, LOCK = {".html": "text/html; charset=utf-8", ".json": "application/json", ".jpg": "image/jpeg"}, threading.Lock()


def clean(d):
    """Only what the page may send: {frame: {done, clicks: [[u, v], ...]}}."""
    out = {}
    for k, v in d.items():
        assert re.fullmatch(r"\d{1,6}", k) and isinstance(v["done"], bool) and len(v["clicks"]) <= 200
        out[k] = dict(done=v["done"], clicks=[[round(float(a), 1), round(float(b), 1)] for a, b in v["clicks"]])
        assert all(0 <= a <= 1920 and 0 <= b <= 1200 for a, b in out[k]["clicks"])
    return out


class Handler(http.server.BaseHTTPRequestHandler):
    def reply(self, code, body=b"", kind="application/json"):
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)

    def local(self):
        return self.headers.get("Host", "") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def do_GET(self):
        path = self.path.split("?")[0].lstrip("/") or "page.html"; f = HERE / path
        if not self.local() or not re.fullmatch(r"page\.html|pictures\.json|clicks_(first|second)\.json|pictures/\d{6}_[12]\.jpg", path):
            return self.reply(404)
        if not f.exists():
            return self.reply(200, b"{}") if path.startswith("clicks") else self.reply(404)
        self.reply(200, f.read_bytes(), TYPES[f.suffix])

    def do_POST(self):
        m = re.fullmatch(r"/save/(first|second)", self.path); n = int(self.headers.get("Content-Length", 0))
        if not self.local() or not m or n > 5_000_000 or self.headers.get("Content-Type") != "application/json":
            return self.reply(400)
        try:
            d = clean(json.loads(self.rfile.read(n)))
        except (ValueError, KeyError, TypeError, AssertionError, AttributeError):
            return self.reply(400)
        f = HERE / f"clicks_{m[1]}.json"
        with LOCK:                                         # only the pictures sent change, so an old tab cannot undo the others
            old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            t = f.with_suffix(".tmp"); t.write_text(json.dumps({**old, **d}), encoding="utf-8"); os.replace(t, f)
        self.reply(200, b"{}")

    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False                            # Windows would let a second one share the port


if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}/"
    try:
        s = Server(("127.0.0.1", PORT), Handler)
    except OSError:                                        # started twice: show the page that is already there
        webbrowser.open(url); sys.exit()
    if "--quiet" not in sys.argv:
        print("The page opens in your browser. Keep this window open while you work, close it when you are finished."); webbrowser.open(url)
    s.serve_forever()
