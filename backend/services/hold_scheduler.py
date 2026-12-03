from datetime import datetime, timezone
from apscheduler.schedulers.background import BackgroundScheduler

from database import db
from models import Event, Hold
from sqlalchemy import select, update


def release_expired_holds(app):
    with app.app_context():
        try:
            now = datetime.now(timezone.utc)

            event_ids = (
                db.session.query(Hold.event_id)
                .filter(
                    Hold.status == "active",
                    Hold.expires_at <= now
                )
                .distinct()
                .all()
            )

            for (event_id,) in event_ids:
                event = db.session.execute(
                    select(Event)
                    .where(Event.id == event_id)
                    .with_for_update()
                ).scalar_one_or_none()

                if event is None:
                    continue

                expired_quantities = db.session.execute(
                    update(Hold)
                    .where(
                        Hold.event_id == event_id,
                        Hold.status == "active",
                        Hold.expires_at <= now
                    )
                    .values(status="expired")
                    .returning(Hold.quantity)
                ).scalars().all()

                total_released = sum(expired_quantities)

                if total_released > 0:
                    if event.available_seats + total_released > event.capacity:
                        raise ValueError(
                            f"Seat count would exceed capacity for event {event_id}"
                        )

                    event.available_seats += total_released

                db.session.commit()

        except Exception as error:
            db.session.rollback()
            print("Hold expiry error:", error)


def start_scheduler(app):
    scheduler = BackgroundScheduler(timezone="UTC")

    scheduler.add_job(
        release_expired_holds,
        trigger="interval",
        seconds=15,
        args=[app],
        id="expire_holds",
        replace_existing=True
    )

    scheduler.start()
    print("Automatic hold expiry scheduler started.")

    return scheduler