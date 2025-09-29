import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from dotenv import load_dotenv


load_dotenv()

db = SQLAlchemy()
migrate = Migrate()


def create_app() -> Flask:
    app = Flask(__name__)

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        database_url = "sqlite:///delivery.db"

    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-secret-key-change-in-production"),
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    db.init_app(app)
    migrate.init_app(app, db)

    # Import models to register with SQLAlchemy metadata
    from . import models  # noqa: F401

    # Register routes
    try:
        from .routes import init_routes
        init_routes(app)
    except Exception:
        # Routes may be imported by app.py; ignore if not available in certain tooling contexts
        pass

    return app


