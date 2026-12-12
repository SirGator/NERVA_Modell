"""Read-only, loopback-only browser for one live or completed recording."""
import argparse
from functools import lru_cache
import gzip
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import threading
from urllib.parse import urlsplit

from .journal import compact
from .partner import TEACHING, decode, visible

DIST = Path(__file__).resolve().parents[2] / "Dashboard/observer-dist"
MAX_DIALOGUE = 2 * 1024 * 1024
MAX_TURNS = 50
STAGES = ("dialogue", "human", "demo", "compare", "repeat", "vary", "contradiction", "revision")
_pixel_lock = threading.Lock()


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


@lru_cache(maxsize=8)
def _reply_frames(root, journal_hash, dialogue_hash):
    """Cache only the detector's first matches for a completed recording."""
    try:
        # Live, manual and older profiles need neither NumPy nor PNG decoding.
        from .reply_pixels import audit
        evidence = audit(root)
        return {r["id"]: (dict(step=r["journal_index"], t=r["frame_t"])
                          if r["journal_index"] is not None else None) for r in evidence["turns"]}
    except (ImportError, OSError, ValueError, TypeError, KeyError, IndexError, RecursionError):
        # An unavailable optional pixel check must not fabricate a negative match.
        return {}


def _add_frame_evidence(root, meta, result):
    if (not meta.get("completed") or meta.get("observations") != 96
            or meta.get("mode") != "tap" or not isinstance(meta.get("config"), dict)
            or meta["config"].get("keyboard") != "ad"
            or not isinstance(meta.get("journal_sha256"), str)
            or meta["social"].get("auto_send") != 4
            or not any("reply" in turn for turn in result["turns"])):
        return
    # Concurrent requests during fast playback should perform one scan.
    with _pixel_lock:
        frames = _reply_frames(root, meta.get("journal_sha256"), meta["dialogue_sha256"])
    for turn in result["turns"]:
        if "reply" not in turn or turn["id"] not in frames:
            continue
        frame = frames[turn["id"]]
        if frame is None:
            if result["end"]:
                turn["display"] = None
        elif frame["step"] <= result["step"] and frame["t"] <= result["at"]:
            turn["display"] = frame


def dialogue(root, log, i):
    """Return only the recorded conversation up to the selected sensor frame.

    The completed final frame also has a separately marked postscript. No
    inference from key presses, and no contact with the VM or the partner.
    """
    meta = decode((root / "meta.json").read_bytes())
    social = meta.get("social")
    if not isinstance(social, dict) or social.get("arm") not in ("free", "static", "interactive", "mixed"):
        raise ValueError("not a classroom recording")
    row, = json.loads(log.range(i, i))
    if not isinstance(row, dict):
        raise ValueError("invalid camera record")
    at = row.get("t")
    if row.get("i") != i or type(at) is not int or not 0 <= at < 2**53:
        raise ValueError("invalid camera timestamp")
    end = bool(meta.get("completed")) and meta.get("observations") == i+1 == log.count()
    result = dict(step=i, at=at, end=end, turns=[], truncated=False)
    if social["arm"] in ("free", "static"):
        return result
    teaching = social.get("teaching", "dialogue")
    if teaching not in TEACHING:
        raise ValueError("invalid classroom role")
    path = root / "dialogue.jsonl"
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing dialogue")
    with path.open("rb") as stream:
        raw = stream.read(MAX_DIALOGUE+1)
    if len(raw) > MAX_DIALOGUE or raw.count(b"\n") > 8192:
        raise ValueError("oversized dialogue")
    if meta.get("completed") and (not raw.endswith(b"\n")
                                  or sha256(raw).hexdigest() != meta.get("dialogue_sha256")):
        raise ValueError("incomplete or modified dialogue")
    turns, pending = {}, {}
    previous = last_id = 0
    # The writer flushes each newline. Never show a partial live event.
    for line in raw.split(b"\n")[:-1]:
        if len(line) > 4096:
            raise ValueError("oversized event")
        event = decode(line)
        t, kind, n = event.get("t"), event.get("type"), event.get("id")
        if type(t) is not int or not previous <= t < 2**53:
            raise ValueError("invalid dialogue timestamp")
        if t > at and not end:
            break
        previous = t
        if kind not in ("request", "reply", "shown"):
            continue
        if type(n) is not int or not 0 < n < 2**53:
            raise ValueError("invalid dialogue ID")
        text, mode = event.get("text"), event.get("mode")
        if kind != "shown" and (not visible(text) or mode not in ("external_ad_scaffold", "free_conversation")):
            raise ValueError("invalid dialogue content")
        item = dict(t=t, after=t > at)
        turn = turns.get(n)
        if kind == "request" and n > last_id:
            turns[n] = dict(id=n, mode=mode, request=dict(item, text=text))
            # The lab chooses a stage before it sends a response. Never
            # expose it, the possible answers or a future correction here.
            pending[n] = (event.get("stage", "dialogue"), event.get("choices"))
            last_id = n
        elif kind == "reply" and turn and "reply" not in turn and mode == turn["mode"]:
            stage, choices = pending.pop(n)
            fallback = event.get("fallback") is not None
            if fallback:
                # The planned feedback was never sent.
                source, stage = "fallback", None
            else:
                if stage not in STAGES or (stage == "contradiction" and teaching != "conflict"):
                    raise ValueError("invalid teaching stage")
                if mode == "external_ad_scaffold" and choices is not None and (
                        not isinstance(choices, list) or text not in choices):
                    raise ValueError("unrecorded response option")
                source = teaching if teaching in ("demo", "human") else (
                    "selection" if mode == "external_ad_scaffold" else "free")
            turn["reply"] = dict(item, text=text, fallback=fallback, source=source, stage=stage)
        elif kind == "shown" and turn and "reply" in turn and "shown" not in turn:
            turn["shown"] = item
        else:
            raise ValueError("unmatched dialogue event")
    result.update(turns=list(turns.values())[-MAX_TURNS:], truncated=len(turns) > MAX_TURNS)
    _add_frame_evidence(root, meta, result)
    return result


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
                if match := re.fullmatch(r"/api/dialogue/([0-9]{1,10})", path):
                    return self.respond(compact(dialogue(root, log, int(match[1]))).encode())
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
            except (BrokenPipeError, ConnectionResetError):
                # The viewer can seek again while a first pixel scan is running.
                return
            except (OSError, IndexError, ValueError, RecursionError):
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
