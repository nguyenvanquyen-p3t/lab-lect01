"""Lab Lect01: registration and simulated WAN latency, using only Python stdlib."""

import argparse
import json
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/static/style.css": ("static/style.css", "text/css; charset=utf-8"),
    "/static/app.js": ("static/app.js", "text/javascript; charset=utf-8"),
}


def validate_registration(data):
    """Always validate on the server, even when the client has checked already."""
    errors = {}
    username = data.get("username", "")
    email = data.get("email", "")
    password = data.get("password", "")

    if not isinstance(username, str) or not re.fullmatch(
        r"[A-Za-z0-9_]{3,20}", username.strip()
    ):
        errors["username"] = "Tên đăng nhập: 3–20 ký tự, chỉ gồm chữ A–Z, a–z, số và _."
    if not isinstance(email, str) or not re.fullmatch(
        r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()
    ):
        errors["email"] = "Email cần đúng dạng ten@example.com và không chứa khoảng trắng."
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        errors["password"] = "Mật khẩu cần từ 8 đến 128 ký tự."
    return errors


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_body(status, body, "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/api/config":
            self.send_json(200, {"delay_ms": self.server.delay_ms})
            return
        if self.path not in FILES:
            self.send_json(404, {"message": "Không tìm thấy trang."})
            return
        filename, content_type = FILES[self.path]
        self.send_body(200, (ROOT / filename).read_bytes(), content_type)

    def do_POST(self):
        if self.path != "/api/register":
            self.send_json(404, {"message": "Không tìm thấy API."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > 4096:
                self.send_json(413, {"message": "Dữ liệu gửi quá lớn."})
                return
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")
        except (ValueError, UnicodeDecodeError):
            self.send_json(400, {"message": "Nội dung phải là một JSON object hợp lệ."})
            return

        # One sleep represents the TOTAL extra round-trip delay, not each direction.
        time.sleep(self.server.delay_ms / 1000)
        start = time.perf_counter()
        errors = validate_registration(data)
        validation_ms = (time.perf_counter() - start) * 1000
        self.send_json(422 if errors else 201, {
            "ok": not errors,
            "errors": errors,
            "message": "Dữ liệu hợp lệ. Đăng ký demo thành công!" if not errors
                       else "Server phát hiện dữ liệu chưa hợp lệ.",
            "delay_ms": self.server.delay_ms,
            "validation_ms": round(validation_ms, 3),
        })
        # This is a validation demo: no accounts or passwords are stored.


def create_server(host="127.0.0.1", port=8000, delay_ms=1500):
    server = ThreadingHTTPServer((host, port), Handler)
    server.delay_ms = delay_ms
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--delay-ms", type=int, default=1500,
                        help="Extra simulated round-trip delay, from 0 to 5000 ms")
    args = parser.parse_args()
    if not 0 <= args.delay_ms <= 5000:
        parser.error("--delay-ms must be between 0 and 5000")
    server = create_server(args.host, args.port, args.delay_ms)
    print(f"Demo: http://{args.host}:{server.server_port}", flush=True)
    print(f"Simulated extra round-trip delay: {args.delay_ms} ms. Ctrl+C to stop.",
          flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
