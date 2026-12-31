#!/usr/bin/env python3
"""Local-only trusted-code Blood compiler service. Never expose it to a network."""
import base64
import json
import os
from pathlib import Path
import shutil
import signal
import selectors
import time
import socket
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = Path(__file__).resolve().parent
PORT = 8787
MAX_REQUEST = 100_000
MAX_WASM = 16 * 1024 * 1024
ORIGINS = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}
FILES = {"/": ("index.html", "text/html; charset=utf-8"),
         "/app.js": ("app.js", "text/javascript; charset=utf-8"),
         "/worker.js": ("worker.js", "text/javascript; charset=utf-8"),
         "/wasi.js": ("wasi.js", "text/javascript; charset=utf-8"),
         "/style.css": ("style.css", "text/css; charset=utf-8")}
BUILD_LOCK = threading.Lock()
MANIFEST = '''Package {
    name: "play"
    version: "0.1.0"
    entry: "play.main"
}
'''

def build(code):
    """Compile local user-supplied trusted source; do NOT execute native code."""
    try:
        valid = isinstance(code, str) and bool(code.strip()) and len(code.encode("utf-8")) <= MAX_REQUEST
    except UnicodeError:
        valid = False
    if not valid:
        return {"ok": False, "log": "Source must be valid UTF-8, non-empty and below 100 KB."}
    blood = shutil.which("blood")
    if not blood:
        return {"ok": False, "log": "Blood was not found on PATH. Run install.sh first."}
    with tempfile.TemporaryDirectory(prefix="blood-play-") as d:
        path = Path(d)
        (path / "package.blood").write_text(MANIFEST, encoding="utf-8")
        (path / "main.blood").write_text(code, encoding="utf-8")
        try:
            proc = subprocess.Popen([blood, "build", "play.main", "--target", "wasm32-wasip1", "-o", "out.wasm"],
                                    cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    start_new_session=True)
            output = bytearray()
            deadline = time.monotonic() + 60
            completed = False
            try:
                with selectors.DefaultSelector() as sel:
                    sel.register(proc.stdout, selectors.EVENT_READ)
                    while sel.get_map():
                        remaining = deadline - time.monotonic()
                        if remaining <= 0 or not sel.select(remaining):
                            return {"ok": False, "log": "Compilation stopped after 60 seconds."}
                        chunk = os.read(proc.stdout.fileno(), 8192)
                        if not chunk:
                            sel.unregister(proc.stdout)
                            break
                        output.extend(chunk)
                        if len(output) > 512_000:
                            return {"ok": False, "log": "Compiler diagnostic output exceeded 512 KB."}
                try:
                    rc = proc.wait(timeout=max(0.001, deadline-time.monotonic()))
                except subprocess.TimeoutExpired:
                    return {"ok": False, "log": "Compilation stopped after 60 seconds."}
                completed = True
            finally:
                if not completed or proc.poll() is None:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    proc.wait()
                proc.stdout.close()
            diagnostics = output[-16000:].decode("utf-8", "replace")
            out = path / "out.wasm"
            if rc or not out.is_file():
                return {"ok": False, "log": diagnostics or "Compilation failed."}
            if out.stat().st_size > MAX_WASM:
                return {"ok": False, "log": "Wasm artifact exceeds the 16 MiB limit."}
            artifact = out.read_bytes()
            if not artifact.startswith(b"\x00asm"):
                return {"ok": False, "log": "Compiler did not produce a Wasm module."}
            return {"ok": True, "log": diagnostics, "wasm": base64.b64encode(artifact).decode("ascii")}
        except OSError as exc:
            return {"ok": False, "log": str(exc)}

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def send(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; connect-src 'self'; worker-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def local(self):
        return self.headers.get_all("Host") in ([f"127.0.0.1:{PORT}"], [f"localhost:{PORT}"])

    def reply(self, status, value):
        self.send(status, json.dumps(value, ensure_ascii=True).encode("utf-8"), "application/json")

    def do_GET(self):
        if not self.local() or self.path not in FILES:
            return self.send(404, b"Not found", "text/plain")
        name, kind = FILES[self.path]
        self.send(200, (HERE / name).read_bytes(), kind)

    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self.local() or self.path != "/build" or origin not in ORIGINS | {None}:
            return self.reply(403, {"ok": False, "log": "Only local requests are allowed."})
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json" or self.headers.get("Transfer-Encoding"):
            return self.reply(415, {"ok": False, "log": "Expected application/json with Content-Length."})
        sizes = self.headers.get_all("Content-Length") or []
        try:
            if len(sizes) != 1 or not sizes[0].isascii() or not sizes[0].isdigit():
                raise ValueError()
            size = int(sizes[0])
        except ValueError:
            return self.reply(400, {"ok": False, "log": "Invalid Content-Length."})
        if not 0 < size <= MAX_REQUEST:
            return self.reply(413, {"ok": False, "log": "Request exceeds 100 KB or is empty."})
        try:
            value = json.loads(self.rfile.read(size))
            if type(value) is not dict or set(value) != {"code"} or type(value["code"]) is not str:
                raise ValueError()
        except (ValueError, UnicodeError, socket.timeout):
            return self.reply(400, {"ok": False, "log": "Invalid source request."})
        if not BUILD_LOCK.acquire(blocking=False):
            return self.reply(429, {"ok": False, "log": "A compilation is already running."})
        try:
            self.reply(200, build(value["code"]))
        finally:
            BUILD_LOCK.release()

if __name__ == "__main__":
    print(f"Blood Playground: http://127.0.0.1:{PORT}", flush=True)
    print("Trusted local code only; do not expose this service.", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
