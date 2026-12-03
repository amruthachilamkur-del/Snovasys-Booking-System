
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy import update, select
from database import db
from models.event import Event
from models.booking import Hold
from datetime import datetime, timezone

events_bp = Blueprint("events", __name__)


# 1. Create a new event (Organiser only)
@events_bp.route("/create", methods=["POST"])
@jwt_required()
def create_event():

    claims = get_jwt()

    if claims.get("role") != "organiser":
        return jsonify({
            "error": "Only organisers can create events"
        }), 403

    data = request.get_json() or {}

    title = data.get("title", "").strip()
    description = data.get("description", "")
    location = data.get("location", "")
    event_date = data.get("event_date")
    capacity = data.get("capacity")

    if not title or not event_date or capacity is None:
        return jsonify({
            "error": "Required fields are missing"
        }), 400

    try:
        capacity = int(capacity)
        parsed_date = datetime.fromisoformat(event_date)
    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid date or capacity"
        }), 400

    if capacity < 1:
        return jsonify({
            "error": "Capacity must be at least 1"
        }), 400

    new_event = Event(
        title=title,
        description=description,
        location=location,
        event_date=parsed_date,
        capacity=capacity,
        available_seats=capacity,
        organiser_id=int(get_jwt_identity())
    )

    try:
        db.session.add(new_event)
        db.session.commit()

        return jsonify({
            "message": "Event created successfully",
            "event_id": new_event.id,
            "capacity": new_event.capacity,
            "available_seats": new_event.available_seats
        }), 201

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Unable to create event"
        }), 500


# 2. Browse all events and release expired holds
@events_bp.route("/", methods=["GET"])
def get_events():

    try:
        now = datetime.now(timezone.utc)

        events = Event.query.order_by(Event.event_date).all()

        event_list = []

        for item in events:

            # Lock the event row
            event = db.session.execute(
                select(Event)
                .where(Event.id == item.id)
                .with_for_update()
                .execution_options(populate_existing=True)
            ).scalar_one_or_none()

            if event is None:
                continue

            # Expire old active holds
            expired_holds = db.session.execute(
                update(Hold)
                .where(
                    Hold.event_id == event.id,
                    Hold.status == "active",
                    Hold.expires_at <= now
                )
                .values(status="expired")
                .returning(Hold.quantity)
            ).scalars().all()

            # Return expired seats to inventory
            expired_quantity = sum(expired_holds)

            if expired_quantity > 0:

                db.session.execute(
                    update(Event)
                    .where(Event.id == event.id)
                    .values(
                        available_seats=
                        Event.available_seats + expired_quantity
                    )
                )

                db.session.refresh(event)

            event_list.append({
                "id": event.id,
                "title": event.title,
                "description": event.description,
                "location": event.location,
                "event_date": event.event_date.isoformat(),
                "capacity": event.capacity,
                "available_seats": event.available_seats
            })

        db.session.commit()

        return jsonify(event_list), 200

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Unable to retrieve events"
        }), 500
