
from database import db
from sqlalchemy import CheckConstraint
from datetime import datetime, timezone


class Event(db.Model):

    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(150), nullable=False)

    description = db.Column(db.Text)

    location = db.Column(db.String(200))

    event_date = db.Column(
        db.DateTime(timezone=True),
        nullable=False
    )

    capacity = db.Column(db.Integer, nullable=False)

    available_seats = db.Column(db.Integer, nullable=False)

    organiser_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        CheckConstraint("capacity >= 1"),
        CheckConstraint("available_seats >= 0"),
        CheckConstraint("available_seats <= capacity"),
    )
