
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone, timedelta

from database import db
from models.event import Event
from models.booking import Hold, Booking

bookings_bp = Blueprint("bookings", __name__)


# --------------------------------------------------
# 1. HOLD SEATS
# --------------------------------------------------

@bookings_bp.route("/hold", methods=["POST"])
@jwt_required()
def hold_seats():

    data = request.get_json() or {}

    event_id = data.get("event_id")
    quantity = data.get("quantity")

    try:
        event_id = int(event_id)
        quantity = int(quantity)

        if event_id < 1 or quantity < 1:
            raise ValueError

    except (ValueError, TypeError):
        return jsonify({
            "error": "Valid event_id and quantity are required"
        }), 400

    user_id = int(get_jwt_identity())
    now = datetime.now(timezone.utc)

    try:
        # Lock event row to prevent concurrent overselling
        event = db.session.execute(
            db.select(Event)
            .where(Event.id == event_id)
            .with_for_update()
        ).scalar_one_or_none()

        if event is None:
            db.session.rollback()
            return jsonify({"error": "Event not found"}), 404

        # Expire old active holds
        expired_holds = db.session.execute(
            update(Hold)
            .where(
                Hold.event_id == event_id,
                Hold.status == "active",
                Hold.expires_at <= now
            )
            .values(status="expired")
            .returning(Hold.quantity)
        ).scalars().all()

        # Return expired seats to inventory
        expired_quantity = sum(expired_holds)

        if expired_quantity:
            db.session.execute(
                update(Event)
                .where(Event.id == event_id)
                .values(
                    available_seats=
                    Event.available_seats + expired_quantity
                )
            )

        # Atomically reserve seats
        result = db.session.execute(
            update(Event)
            .where(
                Event.id == event_id,
                Event.available_seats >= quantity
            )
            .values(
                available_seats=Event.available_seats - quantity
            )
        )

        if result.rowcount != 1:
            db.session.rollback()
            return jsonify({
                "error": "Not enough seats available"
            }), 409

        new_hold = Hold(
            user_id=user_id,
            event_id=event_id,
            quantity=quantity,
            status="active",
            expires_at=now + timedelta(minutes=2)
        )

        db.session.add(new_hold)
        db.session.commit()

        return jsonify({
            "message": "Seats held successfully",
            "hold_id": new_hold.id,
            "event_id": event_id,
            "quantity": quantity,
            "expires_at": new_hold.expires_at.isoformat()
        }), 201

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Unable to hold seats. Please try again."
        }), 500


# --------------------------------------------------
# 2. CONFIRM BOOKING
# --------------------------------------------------

@bookings_bp.route("/confirm", methods=["POST"])
@jwt_required()
def confirm_booking():

    data = request.get_json() or {}

    hold_id = data.get("hold_id")
    idempotency_key = data.get("idempotency_key")

    try:
        hold_id = int(hold_id)

        if hold_id < 1:
            raise ValueError

    except (ValueError, TypeError):
        return jsonify({
            "error": "Valid hold_id is required"
        }), 400

    if not isinstance(idempotency_key, str):
        return jsonify({
            "error": "Idempotency key is required"
        }), 400

    idempotency_key = idempotency_key.strip()

    if not idempotency_key or len(idempotency_key) > 100:
        return jsonify({
            "error": "Idempotency key must contain 1 to 100 characters"
        }), 400

    user_id = int(get_jwt_identity())
    now = datetime.now(timezone.utc)

    try:
        # Check whether this request was already completed
        existing_booking = Booking.query.filter_by(
            user_id=user_id,
            idempotency_key=idempotency_key
        ).first()

        if existing_booking:
            return jsonify({
                "message": "Booking already confirmed",
                "booking_id": existing_booking.id,
                "hold_id": existing_booking.hold_id,
                "status": existing_booking.status
            }), 200

        # Find the event associated with this hold
        initial_hold = db.session.get(Hold, hold_id)

        if initial_hold is None:
            return jsonify({"error": "Hold not found"}), 404

        event_id = initial_hold.event_id

        # Use the same lock order as the hold endpoint:
        # event first, then hold
        event = db.session.execute(
            db.select(Event)
            .where(Event.id == event_id)
            .with_for_update()
        ).scalar_one_or_none()

        if event is None:
            db.session.rollback()
            return jsonify({"error": "Event not found"}), 404

        hold = db.session.execute(
            db.select(Hold)
            .where(Hold.id == hold_id)
            .with_for_update()
        ).scalar_one_or_none()

        if hold is None:
            db.session.rollback()
            return jsonify({"error": "Hold not found"}), 404

        # Check ownership
        if hold.user_id != user_id:
            db.session.rollback()
            return jsonify({
                "error": "You are not allowed to confirm this hold"
            }), 403

        # Check hold status
        if hold.status != "active":
            db.session.rollback()
            return jsonify({
                "error": "This hold is no longer active"
            }), 409

        # Check expiry
        if hold.expires_at <= now:

            hold.status = "expired"

            event.available_seats += hold.quantity

            db.session.commit()

            return jsonify({
                "error": "Hold expired. Please create a new hold."
            }), 409

        # Create confirmed booking
        new_booking = Booking(
            user_id=user_id,
            hold_id=hold.id,
            idempotency_key=idempotency_key,
            status="confirmed"
        )

        # Confirmed holds must no longer count as active holds
        hold.status = "confirmed"

        db.session.add(new_booking)
        db.session.commit()

        return jsonify({
            "message": "Booking confirmed successfully",
            "booking_id": new_booking.id,
            "hold_id": hold.id,
            "event_id": event_id,
            "quantity": hold.quantity,
            "status": new_booking.status
        }), 201

    except IntegrityError:
        # Another simultaneous request may have used the same key
        db.session.rollback()

        existing_booking = Booking.query.filter_by(
            user_id=user_id,
            idempotency_key=idempotency_key
        ).first()

        if existing_booking:
            return jsonify({
                "message": "Booking already confirmed",
                "booking_id": existing_booking.id,
                "hold_id": existing_booking.hold_id,
                "status": existing_booking.status
            }), 200

        return jsonify({
            "error": "Booking could not be confirmed"
        }), 409

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Unable to confirm booking. Please try again."
        }), 500

# --------------------------------------------------
# 3. CANCEL BOOKING
# --------------------------------------------------

@bookings_bp.route("/cancel/<int:booking_id>", methods=["POST"])
@jwt_required()
def cancel_booking(booking_id):

    user_id = int(get_jwt_identity())

    try:
        # Find booking
        initial_booking = db.session.get(Booking, booking_id)

        if initial_booking is None:
            return jsonify({"error": "Booking not found"}), 404

        # Check ownership
        if initial_booking.user_id != user_id:
            return jsonify({
                "error": "You are not allowed to cancel this booking"
            }), 403

        hold_id = initial_booking.hold_id

        initial_hold = db.session.get(Hold, hold_id)

        if initial_hold is None:
            return jsonify({"error": "Hold not found"}), 404

        event_id = initial_hold.event_id

        # Lock rows in consistent order: event, hold, booking
        event = db.session.execute(
            db.select(Event)
            .where(Event.id == event_id)
            .with_for_update()
        ).scalar_one_or_none()

        hold = db.session.execute(
            db.select(Hold)
            .where(Hold.id == hold_id)
            .with_for_update()
        ).scalar_one_or_none()

        booking = db.session.execute(
            db.select(Booking)
            .where(Booking.id == booking_id)
            .with_for_update()
        ).scalar_one_or_none()

        if event is None or hold is None or booking is None:
            db.session.rollback()
            return jsonify({"error": "Booking details not found"}), 404

        # Check ownership again after locking
        if booking.user_id != user_id:
            db.session.rollback()
            return jsonify({"error": "Access denied"}), 403

        # Prevent returning seats more than once
        if booking.status == "cancelled":
            db.session.rollback()
            return jsonify({
                "message": "Booking already cancelled",
                "booking_id": booking.id,
                "status": "cancelled"
            }), 200

        if booking.status != "confirmed" or hold.status != "confirmed":
            db.session.rollback()
            return jsonify({
                "error": "Only confirmed bookings can be cancelled"
            }), 409

        # Cancel booking and hold
        booking.status = "cancelled"
        hold.status = "cancelled"

        # Return seats to inventory
        result = db.session.execute(
            update(Event)
            .where(
                Event.id == event_id,
                Event.available_seats + hold.quantity <= Event.capacity
            )
            .values(
                available_seats=Event.available_seats + hold.quantity
            )
        )

        if result.rowcount != 1:
            db.session.rollback()
            return jsonify({
                "error": "Unable to restore seats"
            }), 409

        db.session.commit()

        return jsonify({
            "message": "Booking cancelled successfully",
            "booking_id": booking.id,
            "event_id": event_id,
            "quantity": hold.quantity,
            "status": "cancelled"
        }), 200

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Unable to cancel booking. Please try again."
        }), 500

# --------------------------------------------------
# 4. MY BOOKINGS
# --------------------------------------------------

@bookings_bp.route("/my-bookings", methods=["GET"])
@jwt_required()
def my_bookings():

    user_id = int(get_jwt_identity())

    try:
        results = (
            db.session.query(Booking, Hold, Event)
            .join(Hold, Booking.hold_id == Hold.id)
            .join(Event, Hold.event_id == Event.id)
            .filter(Booking.user_id == user_id)
            .order_by(Booking.created_at.desc())
            .all()
        )

        bookings_list = []

        for booking, hold, event in results:

            bookings_list.append({
                "booking_id": booking.id,
                "event_id": event.id,
                "event_name": event.title,
                "event_date": event.event_date.isoformat(),
                "location": event.location,
                "quantity": hold.quantity,
                "booking_status": booking.status,
                "booking_date": booking.created_at.isoformat()
            })

        return jsonify({
            "message": "My bookings retrieved successfully",
            "total_bookings": len(bookings_list),
            "bookings": bookings_list
        }), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "error": "Unable to retrieve bookings"
        }), 500
