"""Run the standard-library HTTP server for the transfer API."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from app import TransferApplication
from database import Database


class Handler(BaseHTTPRequestHandler):
    application = None

    def _send(self, status: int, body):
        encoded = json.dumps(body, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _read_body(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None, (400, {"error": "Invalid Content-Length"})
        if length <= 0 or length > 1_000_000:
            return None, (400, {"error": "Request body must be between 1 byte and 1 MB"})
        try:
            body = json.loads(self.rfile.read(length), parse_float=Decimal)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None, (400, {"error": "Request body must contain valid JSON"})
        return body, None

    def _handle(self, method: str, needs_body: bool = False):
        body = None
        if needs_body:
            body, error = self._read_body()
            if error:
                self._send(*error)
                return
        status, response = self.application.handle(method, self.path, body)
        self._send(status, response)

    def do_GET(self):
        if urlsplit(self.path).path in {"/", "/index.html"}:
            page = Path(__file__).with_name("index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(page)
            return
        self._handle("GET")

    def do_POST(self):
        self._handle("POST", needs_body=True)

    def do_PATCH(self):
        self._handle("PATCH")

    def log_message(self, format, *args):
        print(f"{self.log_date_time_string()} {self.address_string()} {format % args}")


def main():
    database = Database()
    database.initialize()
    Handler.application = TransferApplication(database)
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Wiremit transfers API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Wiremit transfers API")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
