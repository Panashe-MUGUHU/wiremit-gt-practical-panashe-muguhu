import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import TransferApplication
from database import Database
from server import Handler


class HttpApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = Database(f"sqlite:///{(Path(self.temp_dir.name) / 'http.db').as_posix()}")
        database.initialize()
        application = TransferApplication(database)

        handler = type("TestHandler", (Handler,), {"application": application})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp_dir.cleanup()

    def request(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"} if data is not None else {},
        )
        try:
            with urlopen(request, timeout=3) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            try:
                return error.code, json.loads(error.read())
            finally:
                error.close()

    def test_http_create_and_invalid_amount(self):
        status, created = self.request("POST", "/transfers", {
            "customerId": "CUST-001",
            "recipientId": "RCPT-001",
            "amount": 100.00,
        })
        self.assertEqual(status, 201)
        self.assertEqual(created["fee"], "3.00")

        status, error = self.request("POST", "/transfers", {
            "customerId": "CUST-001",
            "recipientId": "RCPT-001",
            "amount": 9.99,
        })
        self.assertEqual(status, 400)
        self.assertIn("between USD 10.00 and USD 1,000.00", error["error"])


if __name__ == "__main__":
    unittest.main()
