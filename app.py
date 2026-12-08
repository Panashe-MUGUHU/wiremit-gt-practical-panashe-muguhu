"""HTTP application and transfer business rules."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import re
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from database import Database
from fee import CENT, calculate_fee

ALLOWED_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}
TRANSFER_ID = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


def _money(value) -> Decimal:
    return Decimal(str(value)).quantize(CENT)


def _transfer_json(row) -> dict:
    created_at = row["created_at"]
    if isinstance(created_at, datetime):
        created_at = created_at.isoformat()
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": f"{_money(row['amount']):.2f}",
        "fee": f"{_money(row['fee']):.2f}",
        "total": f"{_money(row['total']):.2f}",
        "status": row["status"],
        "createdAt": str(created_at),
    }


class TransferApplication:
    def __init__(self, database: Database | None = None):
        self.database = database or Database()

    @staticmethod
    def _response(status: int, body: dict):
        return status, body

    def handle(self, method: str, target: str, body=None):
        """Dispatch one request and return an HTTP status and JSON-ready body."""
        parsed = urlsplit(target)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        try:
            if method == "GET" and path == "/health":
                with self.database.session() as connection:
                    self.database.execute(connection, "SELECT 1").fetchone()
                return self._response(200, {"status": "ok"})

            if method == "POST" and path == "/transfers":
                return self._create_transfer(body)

            if method == "GET" and path.startswith("/transfers/"):
                transfer_id = path.removeprefix("/transfers/")
                if not TRANSFER_ID.fullmatch(transfer_id):
                    return self._response(404, {"error": "Transfer not found"})
                return self._get_transfer(transfer_id)

            if method == "PATCH" and path.startswith("/transfers/") and path.endswith("/cancel"):
                transfer_id = path.removeprefix("/transfers/").removesuffix("/cancel").rstrip("/")
                if not TRANSFER_ID.fullmatch(transfer_id):
                    return self._response(404, {"error": "Transfer not found"})
                return self._cancel_transfer(transfer_id)

            if method == "GET" and path.startswith("/customers/") and path.endswith("/transfers"):
                customer_id = path.removeprefix("/customers/").removesuffix("/transfers").rstrip("/")
                status_values = query.get("status")
                status_filter = status_values[0].upper() if status_values else None
                return self._list_customer_transfers(customer_id, status_filter)

            return self._response(404, {"error": "Endpoint not found"})
        except Exception:
            # Keep database details out of public API responses.
            return self._response(503, {"error": "Service temporarily unavailable"})

    def _create_transfer(self, body):
        if not isinstance(body, dict):
            return self._response(400, {"error": "Request body must be a JSON object"})
        missing = [key for key in ("customerId", "recipientId", "amount") if key not in body]
        if missing:
            return self._response(400, {"error": f"Missing required field(s): {', '.join(missing)}"})

        customer_id = body["customerId"]
        recipient_id = body["recipientId"]
        if not isinstance(customer_id, str) or not customer_id.strip():
            return self._response(400, {"error": "customerId must be a non-empty string"})
        if not isinstance(recipient_id, str) or not recipient_id.strip():
            return self._response(400, {"error": "recipientId must be a non-empty string"})
        if isinstance(body["amount"], bool):
            return self._response(400, {"error": "amount must be a number with at most two decimal places"})
        try:
            amount = Decimal(str(body["amount"]))
            if not amount.is_finite() or amount != amount.quantize(CENT):
                raise InvalidOperation
        except (InvalidOperation, ValueError, TypeError):
            return self._response(400, {"error": "amount must be a number with at most two decimal places"})
        if amount < Decimal("10.00") or amount > Decimal("1000.00"):
            return self._response(400, {"error": "amount must be between USD 10.00 and USD 1,000.00"})

        with self.database.session() as connection:
            ownership = self.database.execute(
                connection,
                "SELECT 1 FROM recipients WHERE id = ? AND customer_id = ?",
                (recipient_id, customer_id),
            ).fetchone()
            if ownership is None:
                return self._response(400, {"error": "Customer or recipient was not found, or recipient does not belong to customer"})

            fee = calculate_fee(amount)
            total = amount + fee
            transfer_id = str(uuid4())
            created_at = datetime.now(timezone.utc).isoformat()
            self.database.execute(
                connection,
                """INSERT INTO transfers
                   (id, customer_id, recipient_id, amount, fee, total, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 'PENDING', ?)""",
                (transfer_id, customer_id, recipient_id, str(amount), str(fee), str(total), created_at),
            )
            row = self.database.execute(connection, "SELECT * FROM transfers WHERE id = ?", (transfer_id,)).fetchone()
            return self._response(201, _transfer_json(row))

    def _get_transfer(self, transfer_id: str):
        with self.database.session() as connection:
            row = self.database.execute(connection, "SELECT * FROM transfers WHERE id = ?", (transfer_id,)).fetchone()
            if row is None:
                return self._response(404, {"error": "Transfer not found"})
            return self._response(200, _transfer_json(row))

    def _cancel_transfer(self, transfer_id: str):
        with self.database.session() as connection:
            result = self.database.execute(
                connection,
                "UPDATE transfers SET status = 'CANCELLED' WHERE id = ? AND status = 'PENDING'",
                (transfer_id,),
            )
            if result.rowcount == 0:
                row = self.database.execute(connection, "SELECT status FROM transfers WHERE id = ?", (transfer_id,)).fetchone()
                if row is None:
                    return self._response(404, {"error": "Transfer not found"})
                return self._response(409, {"error": f"Only PENDING transfers can be cancelled (current status: {row['status']})"})
            row = self.database.execute(connection, "SELECT * FROM transfers WHERE id = ?", (transfer_id,)).fetchone()
            return self._response(200, _transfer_json(row))

    def _list_customer_transfers(self, customer_id: str, status_filter: str | None):
        if not customer_id:
            return self._response(404, {"error": "Customer not found"})
        if status_filter is not None and status_filter not in ALLOWED_STATUSES:
            return self._response(400, {"error": "status must be PENDING, PAID, FAILED, or CANCELLED"})
        with self.database.session() as connection:
            customer = self.database.execute(connection, "SELECT 1 FROM customers WHERE id = ?", (customer_id,)).fetchone()
            if customer is None:
                return self._response(404, {"error": "Customer not found"})
            statement = "SELECT * FROM transfers WHERE customer_id = ?"
            parameters = [customer_id]
            if status_filter is not None:
                statement += " AND status = ?"
                parameters.append(status_filter)
            statement += " ORDER BY created_at DESC, id DESC"
            rows = self.database.execute(connection, statement, tuple(parameters)).fetchall()
            return self._response(200, [_transfer_json(row) for row in rows])
