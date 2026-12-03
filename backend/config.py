
import os
from pathlib import Path
from dotenv import load_dotenv

# Find the main project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from the main folder's .env file
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "local-development-key")

    DATABASE_URL = os.getenv("DATABASE_URL")

    if DATABASE_URL:
        # Use psycopg 3 with SQLAlchemy
        if DATABASE_URL.startswith("postgres://"):
            DATABASE_URL = DATABASE_URL.replace(
                "postgres://", "postgresql+psycopg://", 1
            )
        elif DATABASE_URL.startswith("postgresql://"):
            DATABASE_URL = DATABASE_URL.replace(
                "postgresql://", "postgresql+psycopg://", 1
            )

        SQLALCHEMY_DATABASE_URI = DATABASE_URL
        SQLALCHEMY_ENGINE_OPTIONS = {
            "connect_args": {"sslmode": "require"}
        }
    else:
        SQLALCHEMY_DATABASE_URI = "sqlite:///booking.db"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
