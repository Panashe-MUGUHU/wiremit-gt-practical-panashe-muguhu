import tempfile
import unittest
from pathlib import Path

from app import TransferApplication
from database import Database


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test.db"
        self.database = Database(f"sqlite:///{db_path.as_posix()}")
        self.database.initialize()
        self.app = TransferApplication(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_health_endpoint(self):
        status, body = self.app.handle("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_health_reports_database_failure(self):
        class UnavailableDatabase(Database):
            def connect(self):
                raise OSError("database is offline")

        status, body = TransferApplication(UnavailableDatabase("sqlite:///unused.db")).handle("GET", "/health")
        self.assertEqual(status, 503)
        self.assertIn("unavailable", body["error"].lower())

    def test_create_transfer_calculates_fee_and_total(self):
        status, body = self.app.handle("POST", "/transfers", {
            "customerId": "CUST-001",
            "recipientId": "RCPT-001",
            "amount": "100.00",
        })
        self.assertEqual(status, 201)
        self.assertEqual(body["fee"], "3.00")
        self.assertEqual(body["total"], "103.00")
        self.assertEqual(body["status"], "PENDING")

    def test_invalid_amount_returns_400(self):
        status, body = self.app.handle("POST", "/transfers", {
            "customerId": "CUST-001",
            "recipientId": "RCPT-001",
            "amount": "9.99",
        })
        self.assertEqual(status, 400)
        self.assertIn("between USD 10.00 and USD 1,000.00", body["error"])

    def test_recipient_must_belong_to_customer(self):
        status, body = self.app.handle("POST", "/transfers", {
            "customerId": "CUST-001",
            "recipientId": "RCPT-003",
            "amount": "25.00",
        })
        self.assertEqual(status, 400)
        self.assertIn("does not belong", body["error"])

    def test_get_transfer_and_cancel_state_conflict(self):
        status, created = self.app.handle("POST", "/transfers", {
            "customerId": "CUST-001", "recipientId": "RCPT-001", "amount": "25.00",
        })
        self.assertEqual(status, 201)
        status, fetched = self.app.handle("GET", f"/transfers/{created['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["id"], created["id"])
        status, cancelled = self.app.handle("PATCH", f"/transfers/{created['id']}/cancel")
        self.assertEqual(status, 200)
        self.assertEqual(cancelled["status"], "CANCELLED")
        status, body = self.app.handle("PATCH", f"/transfers/{created['id']}/cancel")
        self.assertEqual(status, 409)
        self.assertIn("Only PENDING", body["error"])

    def test_customer_transfer_status_filter(self):
        status, rows = self.app.handle("GET", "/customers/CUST-001/transfers?status=PENDING")
        self.assertEqual(status, 200)
        self.assertTrue(rows)
        self.assertTrue(all(row["status"] == "PENDING" for row in rows))
        self.assertEqual(rows, sorted(rows, key=lambda row: (row["createdAt"], row["id"]), reverse=True))


if __name__ == "__main__":
    unittest.main()
