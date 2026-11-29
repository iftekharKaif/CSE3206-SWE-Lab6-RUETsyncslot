"""Shared pytest fixtures."""
import os
import sys
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from app.config import TestConfig  # noqa: E402
from app.db import connect, init_schema  # noqa: E402
from app.repository import Repository  # noqa: E402

SUNDAY = date(2026, 10, 25)  # a fixed "today" so tests never depend on the real clock


@pytest.fixture
def repo():
    """A real repository on a throw-away in-memory SQLite database."""
    conn = connect(":memory:")
    init_schema(conn)
    yield Repository(conn)
    conn.close()


@pytest.fixture
def world(repo):
    """Small data set: 1 teacher, 2 CRs, 2 rooms, a Sunday routine."""
    w = SimpleNamespace(repo=repo)
    w.admin = repo.add_user("admin", "pw", "Admin", "admin@x", "admin")
    w.teacher = repo.add_user("t1", "pw", "Teacher One", "t1@x", "teacher")
    w.cr_a = repo.add_user("cr_a", "pw", "CR A", "cra@x", "cr", "SEC-A")
    w.cr_b = repo.add_user("cr_b", "pw", "CR B", "crb@x", "cr", "SEC-B")
    w.room = repo.add_room("Room 301", "classroom")
    w.lab = repo.add_room("CSE Lab 2", "lab")
    # Sunday: P1 SEC-A in Room 301, P1 SEC-B in Lab 2, P2 SEC-A in Lab 2
    w.a_p1 = repo.add_routine("Sunday", 1, w.room, "SEC-A", "CSE 3201", w.teacher)
    w.b_p1 = repo.add_routine("Sunday", 1, w.lab, "SEC-B", "CSE 3203", w.teacher)
    w.a_p2 = repo.add_routine("Sunday", 2, w.lab, "SEC-A", "CSE 3206", w.teacher)
    return w


@pytest.fixture
def gateway():
    """Mock of the external e-mail service (network dependency)."""
    from app.services.notification import EmailGateway
    return Mock(spec=EmailGateway)


@pytest.fixture
def app(tmp_path, gateway):
    return create_app(TestConfig, DATABASE=str(tmp_path / "test.db"), EMAIL_GATEWAY=gateway)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login(client):
    def _login(username, password):
        client.get("/logout")
        return client.post("/login", data={"username": username, "password": password},
                           follow_redirects=True)
    return _login


def next_class(app, teacher="rahman", period=1, room="Room 301"):
    """Routine id and the next date (today or later) of a teacher's class."""
    conn = connect(app.config["DATABASE"])
    repo = Repository(conn)
    teacher_id = repo.check_login(teacher, "teacher123").id
    room_id = next(r.id for r in repo.list_rooms() if r.name == room)
    day = date.today()
    while True:
        for e in repo.routine_for_teacher(teacher_id):
            if e.day == day.strftime("%A") and e.period == period and e.room_id == room_id:
                conn.close()
                return e.id, day.isoformat()
        day += timedelta(days=1)
