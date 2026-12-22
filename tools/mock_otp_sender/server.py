"""Local mock OTP HTTP gateway server (real TCP socket) for integration testing."""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class MockOtpGatewayServer:
    """Ephemeral localhost HTTP server simulating an external SMS/OTP delivery gateway."""

    def __init__(self, *, host: str = "127.0.0.1", port: int = 0) -> None:
        self.mode: str = "ok"  # "ok" | "error_503" | "timeout"
        self.timeout_delay_seconds: float = 0.6
        self.received: list[dict[str, Any]] = []
        gateway = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return None

            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    data = json.loads(raw.decode("utf-8"))
                except ValueError:
                    data = {}
                gateway.received.append({"path": self.path, "body": data})

                if gateway.mode == "timeout":
                    time.sleep(gateway.timeout_delay_seconds)
                    try:
                        self.send_response(200)
                        self.end_headers()
                    except OSError:
                        pass
                    return

                if gateway.mode == "error_503":
                    body = json.dumps({"error": "gateway_unavailable"}).encode("utf-8")
                    self.send_response(503)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                body = json.dumps({"status": "accepted"}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._httpd = ThreadingHTTPServer((host, port), _Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        host, port = self._httpd.server_address[:2]
        return f"http://{host}:{port}/v1/otp/send"

    def start(self) -> MockOtpGatewayServer:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=2)

    def __enter__(self) -> MockOtpGatewayServer:
        return self.start()

    def __exit__(self, *_args: Any) -> None:
        self.stop()


if __name__ == "__main__":
    srv = MockOtpGatewayServer(host="127.0.0.1", port=8099).start()
    print(f"Mock OTP gateway listening on {srv.url}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        srv.stop()
