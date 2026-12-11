from decimal import Decimal

from app.db import db as _db
from app.models import Transfer
from app.fees import calculate_fee, calculate_total


def _make_transfer(customer_id=1, recipient_id=1, amount="100.00",
                   status="PENDING"):
    amt = Decimal(amount)
    t = Transfer(
        customer_id=customer_id,
        recipient_id=recipient_id,
        amount=amt,
        fee=calculate_fee(amt),
        total=calculate_total(amt),
        status=status,
    )
    _db.session.add(t)
    _db.session.commit()
    return t


class TestCreateTransfer:
    def test_creates_pending_transfer_with_breakdown(self, client):
        response = client.post("/transfers", json={
            "customerId": 1, "recipientId": 1, "amount": "100.00",
        })
        assert response.status_code == 201
        data = response.get_json()["data"]
        assert data["amount"] == "100.00"
        assert data["fee"]    == "3.00"
        assert data["total"]  == "103.00"
        assert data["status"] == "PENDING"
        assert data["customerId"]  == 1
        assert data["recipientId"] == 1
        assert "id" in data
        assert "createdAt" in data

    def test_uses_minimum_fee_for_small_amount(self, client):
        response = client.post("/transfers", json={
            "customerId": 1, "recipientId": 1, "amount": "10.00",
        })
        assert response.status_code == 201
        data = response.get_json()["data"]
        assert data["fee"]   == "2.00"
        assert data["total"] == "12.00"

    def test_rejects_amount_below_minimum(self, client):
        response = client.post("/transfers", json={
            "customerId": 1, "recipientId": 1, "amount": "9.99",
        })
        assert response.status_code == 400
        assert response.get_json()["error"] == "invalid_amount"

    def test_rejects_amount_above_maximum(self, client):
        response = client.post("/transfers", json={
            "customerId": 1, "recipientId": 1, "amount": "1000.01",
        })
        assert response.status_code == 400
        assert response.get_json()["error"] == "invalid_amount"

    def test_rejects_non_numeric_amount(self, client):
        response = client.post("/transfers", json={
            "customerId": 1, "recipientId": 1, "amount": "lots",
        })
        assert response.status_code == 400
        assert response.get_json()["error"] == "invalid_amount"

    def test_rejects_missing_fields(self, client):
        response = client.post("/transfers", json={"customerId": 1})
        assert response.status_code == 400
        assert response.get_json()["error"] == "missing_field"
        msg = response.get_json()["message"]
        assert "recipientId" in msg
        assert "amount" in msg

    def test_rejects_non_object_body(self, client):
        response = client.post("/transfers", json=["not", "an", "object"])
        assert response.status_code == 400
        assert response.get_json()["error"] == "invalid_body"

    def test_rejects_unknown_customer(self, client):
        response = client.post("/transfers", json={
            "customerId": 999, "recipientId": 1, "amount": "100.00",
        })
        assert response.status_code == 400
        assert response.get_json()["error"] == "customer_not_found"

    def test_rejects_unknown_recipient(self, client):
        response = client.post("/transfers", json={
            "customerId": 1, "recipientId": 999, "amount": "100.00",
        })
        assert response.status_code == 400
        assert response.get_json()["error"] == "recipient_not_found"

    def test_rejects_recipient_not_owned_by_customer(self, client):
        response = client.post("/transfers", json={
            "customerId": 1, "recipientId": 3, "amount": "100.00",
        })
        assert response.status_code == 400
        assert response.get_json()["error"] == "recipient_not_owned_by_customer"


class TestGetTransfer:
    def test_returns_transfer_by_id(self, client):
        t = _make_transfer()
        response = client.get(f"/transfers/{t.id}")
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert data["id"] == t.id
        assert data["amount"] == "100.00"

    def test_returns_404_for_missing_transfer(self, client):
        response = client.get("/transfers/999999")
        assert response.status_code == 404
        assert response.get_json()["error"] == "transfer_not_found"


class TestCancelTransfer:
    def test_cancels_pending_transfer(self, client):
        t = _make_transfer(status="PENDING")
        response = client.patch(f"/transfers/{t.id}/cancel")
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert data["status"] == "CANCELLED"
        _db.session.expire_all()
        refreshed = _db.session.get(Transfer, t.id)
        assert refreshed.status == "CANCELLED"

    def test_returns_409_when_already_cancelled(self, client):
        t = _make_transfer(status="CANCELLED")
        response = client.patch(f"/transfers/{t.id}/cancel")
        assert response.status_code == 409
        assert response.get_json()["error"] == "already_cancelled"

    def test_returns_409_when_completed(self, client):
        t = _make_transfer(status="COMPLETED")
        response = client.patch(f"/transfers/{t.id}/cancel")
        assert response.status_code == 409
        assert response.get_json()["error"] == "cannot_cancel_transfer"

    def test_returns_404_for_missing_transfer(self, client):
        response = client.patch("/transfers/999999/cancel")
        assert response.status_code == 404
        assert response.get_json()["error"] == "transfer_not_found"


class TestListCustomerTransfers:
    def test_returns_transfers_newest_first(self, client):
        t1 = _make_transfer(amount="10.00")
        t2 = _make_transfer(amount="20.00")
        t3 = _make_transfer(amount="30.00")
        response = client.get("/customers/1/transfers")
        assert response.status_code == 200
        ids = [t["id"] for t in response.get_json()["data"]]
        assert ids == [t3.id, t2.id, t1.id]

    def test_filters_by_status(self, client):
        _make_transfer(status="PENDING")
        _make_transfer(status="COMPLETED")
        _make_transfer(status="CANCELLED")
        response = client.get("/customers/1/transfers?status=PENDING")
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert len(data) == 1
        assert data[0]["status"] == "PENDING"

    def test_rejects_invalid_status_filter(self, client):
        response = client.get("/customers/1/transfers?status=BOGUS")
        assert response.status_code == 400
        assert response.get_json()["error"] == "invalid_status"

    def test_returns_empty_list_for_customer_with_no_transfers(self, client):
        response = client.get("/customers/3/transfers")
        assert response.status_code == 200
        assert response.get_json()["data"] == []

    def test_returns_empty_list_for_unknown_customer(self, client):
        response = client.get("/customers/999/transfers")
        assert response.status_code == 200
        assert response.get_json()["data"] == []
