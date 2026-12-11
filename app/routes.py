from decimal import Decimal

from flask import Blueprint, jsonify, request
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db import db
from app.errors import error_response
from app.fees import calculate_fee, calculate_total, validate_amount
from app.models import Customer, Recipient, Transfer, TRANSFER_STATUSES

from flask import send_from_directory

bp = Blueprint("api", __name__)


def serialize_transfer(t: Transfer) -> dict:
    """Turn a Transfer row into a JSON-safe dict.

    Money fields are serialized as STRINGS to preserve precision.
    """
    return {
        "id":           t.id,
        "customerId":   t.customer_id,
        "recipientId":  t.recipient_id,
        "amount":       str(t.amount),
        "fee":          str(t.fee),
        "total":        str(t.total),
        "status":       t.status,
        "createdAt":    t.created_at.isoformat(),
        "updatedAt":    t.updated_at.isoformat(),
    }

@bp.get("/")
def index():
    """Serve the simple web UI for the transfers API."""
    return send_from_directory("static", "index.html")


@bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok"}), 200
    except OperationalError:
        return error_response(503, "database_unavailable", "database unreachable")


@bp.post("/transfers")
def create_transfer():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response(400, "invalid_body",
                              "request body must be a JSON object")

    missing = [k for k in ("customerId", "recipientId", "amount")
               if k not in body]
    if missing:
        return error_response(400, "missing_field",
                              f"missing required field(s): {', '.join(missing)}")

    customer_id  = body["customerId"]
    recipient_id = body["recipientId"]
    amount       = body["amount"]

    amount_err = validate_amount(amount)
    if amount_err:
        return error_response(400, "invalid_amount", amount_err)

    customer = db.session.get(Customer, customer_id)
    if customer is None:
        return error_response(400, "customer_not_found",
                              f"customer {customer_id} does not exist")

    recipient = db.session.get(Recipient, recipient_id)
    if recipient is None:
        return error_response(400, "recipient_not_found",
                              f"recipient {recipient_id} does not exist")

    if recipient.customer_id != customer.id:
        return error_response(
            400, "recipient_not_owned_by_customer",
            f"recipient {recipient_id} does not belong to customer {customer_id}"
        )

    amount_dec = Decimal(str(amount))
    fee        = calculate_fee(amount_dec)
    total      = calculate_total(amount_dec)

    transfer = Transfer(
        customer_id=customer.id,
        recipient_id=recipient.id,
        amount=amount_dec,
        fee=fee,
        total=total,
        status="PENDING",
    )
    db.session.add(transfer)
    db.session.commit()

    return jsonify({"data": serialize_transfer(transfer)}), 201


@bp.get("/transfers/<int:transfer_id>")
def get_transfer(transfer_id: int):
    transfer = db.session.get(Transfer, transfer_id)
    if transfer is None:
        return error_response(404, "transfer_not_found",
                              f"transfer {transfer_id} does not exist")
    return jsonify({"data": serialize_transfer(transfer)}), 200


@bp.patch("/transfers/<int:transfer_id>/cancel")
def cancel_transfer(transfer_id: int):
    transfer = db.session.get(Transfer, transfer_id)
    if transfer is None:
        return error_response(404, "transfer_not_found",
                              f"transfer {transfer_id} does not exist")

    if transfer.status == "CANCELLED":
        return error_response(409, "already_cancelled",
                              "transfer is already cancelled")

    if transfer.status != "PENDING":
        return error_response(
            409, "cannot_cancel_transfer",
            f"cannot cancel a transfer in status '{transfer.status}'"
        )

    transfer.status = "CANCELLED"
    db.session.commit()

    return jsonify({"data": serialize_transfer(transfer)}), 200


@bp.get("/customers/<int:customer_id>/transfers")
def list_customer_transfers(customer_id: int):
    status_filter = request.args.get("status")
    if status_filter is not None and status_filter not in TRANSFER_STATUSES:
        return error_response(
            400, "invalid_status",
            f"status must be one of: {', '.join(TRANSFER_STATUSES)}"
        )

    query = Transfer.query.filter_by(customer_id=customer_id)
    if status_filter is not None:
        query = query.filter_by(status=status_filter)
    query = query.order_by(Transfer.created_at.desc())

    transfers = query.all()
    return jsonify({"data": [serialize_transfer(t) for t in transfers]}), 200