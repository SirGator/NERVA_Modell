"""Read-only, loopback-only browser for one live or completed recording."""
import argparse
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import threading
from urllib.parse import urlsplit

from .journal import compact

DIST = Path(__file__).resolve().parents[2] / "Dashboard/observer-dist"


class Log:
    """Incremental byte offsets avoid rescanning long recordings on every poll."""
    def __init__(self, path):
        self.path = path
        self.end = 0
        self.offsets = []
        self.lock = threading.Lock()

    def count(self):
        if not self.path.exists():
            return 0
        with self.lock, self.path.open("rb") as f:
            f.seek(self.end)
            while line := f.readline():
                if not line.endswith(b"\n"):
                    break
                self.offsets.append(self.end)
                self.end = f.tell()
            return len(self.offsets)

    def range(self, first, last):
        count = self.count()
        if not 0 <= first <= last < count or last - first >= 200:
            raise IndexError("invalid timeline range")
        with self.path.open("rb") as f:
            f.seek(self.offsets[first])
            return b"[" + b",".join(f.readline() for _ in range(first, last+1)) + b"]"


def handler(root):
    log = Log(root / "journal.jsonl")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def respond(self, content, mime="application/json", compressed=False, immutable=False):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "private, max-age=3600" if immutable else "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            if compressed:
                self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
                self.send_error(403)
                return
            path = urlsplit(self.path).path
            try:
                if path == "/api/status":
                    meta = root / "meta.json"
                    data = json.loads(meta.read_bytes()) if meta.is_file() else {}
                    data.pop("parent", None)
                    data["count"] = log.count()
                    return self.respond(compact(data).encode())
                if path == "/api/header":
                    return self.respond((root / "header.json.gz").read_bytes(), compressed=True)
                if match := re.fullmatch(r"/api/range/(\d{1,10})/(\d{1,10})", path):
                    raw = log.range(*map(int, match.groups()))
                    return self.respond(gzip.compress(raw, 1), compressed=True)
                if match := re.fullmatch(r"/api/window/(\d{1,10})", path):
                    file = root / "windows" / (match[1] + ".json.gz")
                    return self.respond(file.read_bytes(), compressed=True)
                if match := re.fullmatch(r"/api/frame/([0-9a-f]{64})", path):
                    file = root / "frames" / (match[1] + ".png")
                    return self.respond(file.read_bytes(), "image/png", immutable=True)
                if path == "/favicon.svg":
                    return self.respond((DIST / "favicon.svg").read_bytes(), "image/svg+xml")
                if path == "/":
                    return self.respond((DIST / "observer.html").read_bytes(), "text/html; charset=utf-8")
                if match := re.fullmatch(r"/assets/([a-zA-Z0-9_-]+\.(js|css))", path):
                    mime = "text/javascript" if match[2] == "js" else "text/css"
                    return self.respond((DIST / "assets" / match[1]).read_bytes(), mime)
            except (OSError, IndexError, ValueError):
                pass
            self.send_error(404)
    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--port", type=int, default=8767)
    args = parser.parse_args()
    if not (DIST / "observer.html").is_file():
        parser.error("build the observer UI with npm run observer in Dashboard/frontend")
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler(args.folder.resolve())) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
