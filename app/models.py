from datetime import datetime, timezone
from app.db import db


def _utcnow():
    """Return the current time as a timezone-aware UTC datetime.

    Replaces `datetime.utcnow()` (deprecated in Python 3.12+) with the
    modern equivalent. Timezone-aware datetimes are also more correct:
    they carry the UTC marker so comparisons across zones are unambiguous.
    """
    return datetime.now(timezone.utc)


class Customer(db.Model):
    __tablename__ = "customers"

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(120), nullable=False)
    email      = db.Column(db.String(200), nullable=False, unique=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False,
                           default=_utcnow)

    recipients = db.relationship("Recipient", back_populates="customer",
                                 cascade="all, delete-orphan")
    transfers  = db.relationship("Transfer",  back_populates="customer",
                                 cascade="all, delete-orphan")


class Recipient(db.Model):
    __tablename__ = "recipients"

    id             = db.Column(db.Integer, primary_key=True)
    customer_id    = db.Column(db.Integer,
                               db.ForeignKey("customers.id", ondelete="CASCADE"),
                               nullable=False)
    name           = db.Column(db.String(120), nullable=False)
    account_number = db.Column(db.String(40),  nullable=False)
    created_at     = db.Column(db.DateTime(timezone=True), nullable=False,
                               default=_utcnow)

    customer  = db.relationship("Customer", back_populates="recipients")
    transfers = db.relationship("Transfer", back_populates="recipient")


class Transfer(db.Model):
    __tablename__ = "transfers"

    id           = db.Column(db.Integer, primary_key=True)
    customer_id  = db.Column(db.Integer,
                             db.ForeignKey("customers.id", ondelete="CASCADE"),
                             nullable=False)
    recipient_id = db.Column(db.Integer,
                             db.ForeignKey("recipients.id", ondelete="RESTRICT"),
                             nullable=False)
    amount       = db.Column(db.Numeric(12, 2), nullable=False)
    fee          = db.Column(db.Numeric(12, 2), nullable=False)
    total        = db.Column(db.Numeric(12, 2), nullable=False)
    status       = db.Column(db.String(20),    nullable=False, default="PENDING")
    created_at   = db.Column(db.DateTime(timezone=True), nullable=False,
                             default=_utcnow)
    updated_at   = db.Column(db.DateTime(timezone=True), nullable=False,
                             default=_utcnow, onupdate=_utcnow)

    customer  = db.relationship("Customer",  back_populates="transfers")
    recipient = db.relationship("Recipient", back_populates="transfers")


# Single source of truth for status values used by routes and tests.
TRANSFER_STATUSES = ("PENDING", "COMPLETED", "CANCELLED")

