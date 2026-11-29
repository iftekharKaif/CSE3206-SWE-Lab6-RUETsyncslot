"""RUET SyncSlot - Smart Room & Lab Allocation System (Flask app factory)."""
import os

import click
from flask import Flask

from .config import Config
from .context import close_connection
from .db import connect, init_schema
from .repository import Repository
from .seed import seed


def init_db(db_path, with_demo_data=True):
    conn = connect(db_path)
    init_schema(conn)
    if with_demo_data:
        seed(Repository(conn))
    conn.close()


def create_app(config_object=Config, **overrides):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.config.update(overrides)

    db_path = app.config["DATABASE"]
    if not os.path.exists(db_path):
        init_db(db_path)

    app.teardown_appcontext(close_connection)

    from .routes import auth, cancel, dashboard, notifications, requests
    app.register_blueprint(auth.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(cancel.bp)
    app.register_blueprint(requests.bp)
    app.register_blueprint(notifications.bp)

    @app.cli.command("reset-db")
    def reset_db_command():
        """Drop all tables and load the demo routine again."""
        init_db(app.config["DATABASE"])
        click.echo("Database reset with demo data.")

    return app
