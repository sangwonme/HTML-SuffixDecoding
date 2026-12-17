"""Generative UI demo server (standard library only).

Usage: python3 scripts/serve_app.py [--port 8600] [--host 127.0.0.1] [--model stub] [--condition NAME]
  --model module:callable   callable(stage, prompt, context) -> text; "stub" is the canned stand-in, genui.gemma_model:gemma is Gemma
  --host 0.0.0.0            lets phones on the same network connect (no login: use only on a trusted network)
Open http://127.0.0.1:8600/ for the demo (typing on the left, phone on the right, steps and times shown),
or http://127.0.0.1:8600/?p=P01 for participant P01 (phone only). Logs: runs/usertest/<date>_<session>.jsonl (not in git).
"""
import argparse
import importlib
import json
import re
import sys
import threading
import zlib
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from genui.agent import Agent, Session  # noqa: E402

WEB = ROOT / "src" / "genui" / "web"
PAGES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}
LOGS = ROOT / "runs" / "usertest"
CSP = "default-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
MAX_BODY, MAX_SESSIONS = 20_000, 200


def picture(path: str) -> str:
    """Placeholder image: a soft color and simple shapes that depend on the path."""
    h = zlib.crc32(path.encode())
    a, b = h % 360, (h >> 9) % 360
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 220"><rect width="400" height="220" fill="hsl({a} 35% 82%)"/>'
            f'<circle cx="{60 + h % 280}" cy="{40 + (h >> 5) % 80}" r="34" fill="hsl({b} 45% 90%)"/>'
            f'<path d="M0 220 L{90 + h % 90} {90 + (h >> 7) % 50} L230 200 L{290 + (h >> 4) % 50} {70 + (h >> 11) % 60} L400 190 V220Z" fill="hsl({a} 30% 62%)"/></svg>')


def tap_text(tap: dict) -> str:
    """A tap as a sentence for the model."""
    g = {k: str(tap.get(k) or "")[:200] for k in ("label", "name", "value", "near")}
    values = tap.get("values") if isinstance(tap.get("values"), dict) else {}
    extra = ([f"{g['name']}={g['value']}"] if g["name"] and g["value"] else []) + [f"{str(k)[:60]}={str(v)[:300]}" for k, v in list(values.items())[:20]]
    return f"Tapped \"{g['label']}\"" + (f" on \"{g['near']}\"" if g["near"] else "") + (f" with {', '.join(extra)}" if extra else "")


def make_handler(agent: Agent, info: dict):
    sessions, lock = {}, threading.Lock()  # one model and one API store at a time

    class Handler(BaseHTTPRequestHandler):
        def send(self, code: int, body, kind: str):
            data = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            for k, v in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(data))), ("Cache-Control", "max-age=3600" if kind.startswith("image") else "no-store"),
                         ("Content-Security-Policy", CSP), ("X-Content-Type-Options", "nosniff")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path in PAGES:
                self.send(200, (WEB / PAGES[path][0]).read_bytes(), PAGES[path][1])
            elif path.startswith("/img/"):
                self.send(200, picture(path), "image/svg+xml")
            else:
                self.send(404, "not found", "text/plain")

        def do_POST(self):
            size = self.headers.get("Content-Length", "")
            # the JSON content type makes browsers block requests from other sites (no CORS headers here)
            if not size.isdigit() or int(size) > MAX_BODY or self.headers.get_content_type() != "application/json":
                return self.send(400, "bad request", "text/plain")
            try:
                body = json.loads(self.rfile.read(int(size)))
                sid = body["session"]
                if not re.fullmatch(r"[\w-]{8,64}", sid):
                    raise ValueError("session")
                text = tap_text(body["tap"]) if body.get("tap") else str(body.get("text") or "").strip()[:500]
                if self.path not in ("/api/turn", "/api/confirm") or (self.path == "/api/turn" and not text):
                    raise ValueError("request")
            except (ValueError, KeyError, TypeError, AttributeError):
                return self.send(400, "bad request", "text/plain")
            self.send_response(200)  # no length: one JSON event per line until the connection closes
            for k, v in (("Content-Type", "application/x-ndjson; charset=utf-8"), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff")):
                self.send_header(k, v)
            self.end_headers()

            def emit(event):
                try:
                    self.wfile.write((json.dumps(event, ensure_ascii=False) + "\n").encode())
                    self.wfile.flush()
                except OSError:
                    pass  # the page was closed; finish the turn so the session stays consistent
            if lock.locked():
                emit({"step": "wait"})
            with lock:
                if sid not in sessions and len(sessions) >= MAX_SESSIONS:
                    sessions.pop(next(iter(sessions)))
                s = sessions.setdefault(sid, Session())
                out = agent.turn(s, text, emit) if self.path == "/api/turn" else agent.confirm(s, body.get("yes") is True, emit)
                LOGS.mkdir(parents=True, exist_ok=True)
                with open(LOGS / f"{datetime.now():%Y-%m-%d}_{sid}.jsonl", "a", encoding="utf-8") as f:
                    f.write(json.dumps({"time": datetime.now().isoformat(timespec="milliseconds"), **info, "session": sid,
                                        "participant": str(body.get("participant", ""))[:40], "kind": "tap" if body.get("tap") else self.path[5:],
                                        "think_ms": body.get("think_ms"), **out["log"], "confirm": out["confirm"], "html": out["html"]}, ensure_ascii=False) + "\n")
            emit({"done": True, "html": out["html"], "confirm": out["confirm"], "ms": out["log"]["ms"]})

        def log_message(self, *args):
            pass

    return Handler


def load_model(name: str):
    if name == "stub":
        name = "genui.stub_model:stub"
    module, _, attr = name.partition(":")
    model = getattr(importlib.import_module(module), attr)
    getattr(model, "load", lambda: None)()  # before the first participant, not during their first request
    return model


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8600)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--model", default="stub")
    ap.add_argument("--condition", default="", help="written to the log, e.g. gemma or ours; participants do not see it")
    a = ap.parse_args()
    agent = Agent(load_model(a.model))
    agent.turn(Session(), "hello")  # reads the long app list once, so the first real request does not wait for it
    handler = make_handler(agent, {"model": a.model, "condition": a.condition})
    print(f"http://{a.host}:{a.port}/  model={a.model}", flush=True)
    ThreadingHTTPServer((a.host, a.port), handler).serve_forever()
