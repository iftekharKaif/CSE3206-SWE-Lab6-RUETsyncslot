"""Tests for the Manual Cancellation module and the Observer pattern."""
from unittest.mock import Mock

import pytest

from app.models import User
from app.services.cancellation import (CancellationError, CancellationService,
                                       SlotObserver)
from tests.conftest import SUNDAY


def service(world):
    return CancellationService(world.repo, clock=lambda: SUNDAY)


def teacher(world):
    return world.repo.get_user(world.teacher)


def test_cancel_frees_slot_and_notifies_every_observer(world):
    svc = service(world)
    first, second = Mock(spec=SlotObserver), Mock(spec=SlotObserver)
    svc.attach(first)
    svc.attach(second)
    slot = svc.cancel_class(teacher(world), world.a_p1, "2026-10-25")
    first.on_slot_freed.assert_called_once_with(slot)
    second.on_slot_freed.assert_called_once_with(slot)
    assert world.repo.is_cancelled(world.a_p1, "2026-10-25")


def test_detached_observer_is_not_called(world):
    svc = service(world)
    observer = Mock(spec=SlotObserver)
    svc.attach(observer)
    svc.attach(observer)          # attaching twice keeps one copy
    svc.detach(observer)
    svc.cancel_class(teacher(world), world.a_p1, "2026-10-25")
    observer.on_slot_freed.assert_not_called()


def test_admin_can_cancel_any_class(world):
    admin = world.repo.get_user(world.admin)
    assert service(world).cancel_class(admin, world.a_p1, "2026-11-01").date == "2026-11-01"


@pytest.mark.parametrize("case, message", [
    ("cr", "Only teachers"),
    ("other_teacher", "own classes"),
    ("past", "past"),
    ("wrong_day", "held on Sunday"),
    ("twice", "already cancelled"),
    ("missing", "not found"),
])
def test_invalid_cancellations(world, case, message):
    svc = service(world)
    user, routine_id, day = teacher(world), world.a_p1, "2026-10-25"
    if case == "cr":
        user = world.repo.get_user(world.cr_a)
    elif case == "other_teacher":
        user = User(99, "x", "Other", "o@x", "teacher")
    elif case == "past":
        day = "2026-10-18"
    elif case == "wrong_day":
        day = "2026-10-26"
    elif case == "twice":
        svc.cancel_class(user, routine_id, day)
    elif case == "missing":
        routine_id = 999
    with pytest.raises(CancellationError, match=message):
        svc.cancel_class(user, routine_id, day)

