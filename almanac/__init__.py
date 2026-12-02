"""Almanac: a taxonomy-linked farm record book with historical market pricing."""
import os
import secrets

from flask import Flask

from . import db


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE_URL=os.environ.get("DATABASE_URL", "postgresql:///almanac"),
        # Signs the session cookie that says who is signed in. Without
        # SECRET_KEY set, a new random key each start signs everyone out.
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        # One shared account for every farmer, for now.
        FARMER_USERNAME=os.environ.get("FARMER_USERNAME", "farmer"),
        FARMER_PASSWORD=os.environ.get("FARMER_PASSWORD", "123"),
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    app.jinja_env.filters["blank"] = lambda value: "" if value is None else value
    app.jinja_env.filters["money"] = lambda value: "" if value is None else f"${value:,.2f}"
    app.jinja_env.filters["qty"] = lambda value: "" if value is None else f"{value:,.2f}".rstrip("0").rstrip(".")

    from . import advanced, auth, catalog, events, farms, main, plots

    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(farms.bp)
    app.register_blueprint(plots.bp)
    app.register_blueprint(catalog.bp)
    app.register_blueprint(events.bp)
    app.register_blueprint(advanced.bp)

    return app
