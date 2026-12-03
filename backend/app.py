from services.hold_scheduler import start_scheduler
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from routes.bookings import bookings_bp
from config import Config
from database import db
from models import User, Event, Hold, Booking
from routes.auth import auth_bp
from routes.events import events_bp


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    app.config["JWT_SECRET_KEY"] = app.config["SECRET_KEY"]

    CORS(app)

    db.init_app(app)

    JWTManager(app)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(events_bp, url_prefix="/api/events")
    app.register_blueprint(bookings_bp, url_prefix="/api/bookings")

    with app.app_context():
        db.create_all()

    @app.route("/")
    def home():
        return {
            "message": "Snovasys Event Booking API is running!",
            "status": "success"
        }

    return app


app = create_app()


if __name__ == "__main__":
    scheduler = start_scheduler(app)
    app.run(debug=True, use_reloader=False)