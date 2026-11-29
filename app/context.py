"""Per-request access to the database (repository) and the services."""
from flask import current_app, g

from .db import connect
from .repository import Repository


def get_repo():
    if "repo" not in g:
        g.conn = connect(current_app.config["DATABASE"])
        g.repo = Repository(g.conn)
    return g.repo


def get_services():
    if "services" not in g:
        from .services import build_services  # imported lazily: services are optional per page
        g.services = build_services(get_repo(), current_app.config.get("EMAIL_GATEWAY"))
    return g.services


def close_connection(_exc=None):
    g.pop("services", None)
    g.pop("repo", None)
    conn = g.pop("conn", None)
    if conn is not None:
        conn.close()
