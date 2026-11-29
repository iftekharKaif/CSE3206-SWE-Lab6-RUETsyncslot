"""TDD unit tests for the FCFS Allocation Engine and the Template Method.

Repository, validator and notifier are all mocks, so the engine was built
and tested before the real validator and notification modules existed.
"""
from unittest.mock import ANY, MagicMock, Mock

from app.models import Booking, BookingRequest, FreedSlot, User
from app.services.allocation import (AllocationEngine, AnyRoomAllocation,
                                     SpecificRoomAllocation)
from tests.conftest import SUNDAY

SLOT = FreedSlot(id=11, routine_id=1, date="2026-10-25", period=1, room_id=1)


def request(kind="any", room_id=None, req_id=1, section="SEC-B"):
    return BookingRequest(requester_id=3, section=section, course="Makeup", kind=kind,
                          room_id=room_id, id=req_id, created_at="2026-10-24T10:00:00")


def mocked_process(cls=AnyRoomAllocation, role="cr", free=True, claim=True):
    repo, validator, notifier = Mock(), Mock(), Mock()
    repo.get_user.return_value = User(3, "cr_b", "CR B", "crb@x", role, "SEC-B")
    repo.claim_slot.return_value = claim
    repo.create_booking.return_value = Booking(1, 1, SLOT.id)
    repo.room_name.return_value = "Room 301"
    validator.is_free.return_value = free
    return cls(repo, validator, notifier), repo, validator, notifier


# ---------------- Template Method ----------------
def test_template_runs_steps_in_fixed_order():
    process, *_ = mocked_process()
    manager = MagicMock()
    for step in ("authenticate", "validate_clash", "execute_allocation", "notify"):
        setattr(process, step, getattr(manager, step))
    manager.authenticate.return_value = True
    manager.validate_clash.return_value = True
    process.run(request(), SLOT)
    assert [c[0] for c in manager.mock_calls] == [
        "authenticate", "validate_clash", "execute_allocation", "notify"]


def test_successful_run_books_slot_and_notifies():
    process, repo, _, notifier = mocked_process()
    booking = process.run(request(), SLOT)
    assert booking.slot_id == SLOT.id
    repo.mark_fulfilled.assert_called_once_with(1)
    notifier.send.assert_called_once()
    assert "Room 301" in notifier.send.call_args[0][1]


def test_admin_role_is_not_allowed_to_book():
    process, repo, _, notifier = mocked_process(role="admin")
    assert process.run(request(), SLOT) is None
    repo.claim_slot.assert_not_called()
    notifier.send.assert_not_called()


def test_clash_stops_allocation():
    process, repo, _, _ = mocked_process(free=False)
    assert process.run(request(), SLOT) is None
    repo.claim_slot.assert_not_called()


def test_slot_taken_by_someone_else_is_not_booked():
    process, repo, _, notifier = mocked_process(claim=False)
    assert process.run(request(), SLOT) is None
    repo.create_booking.assert_not_called()
    notifier.send.assert_not_called()


def test_specific_request_rejects_other_room():
    process, _, validator, _ = mocked_process(cls=SpecificRoomAllocation)
    assert process.run(request("specific", room_id=2), SLOT) is None
    validator.is_free.assert_not_called()


def test_specific_request_accepts_its_room():
    process, *_ = mocked_process(cls=SpecificRoomAllocation)
    assert process.run(request("specific", room_id=1), SLOT) is not None


# ---------------- Engine with a mocked repository ----------------
def test_submit_takes_chronologically_first_free_slot():
    repo, validator, notifier = Mock(), Mock(), Mock()
    later = FreedSlot(12, 2, "2026-10-26", 1, 1)
    repo.add_request.side_effect = lambda r: r
    repo.available_slots.return_value = [SLOT, later]
    repo.get_user.return_value = User(3, "cr_b", "CR B", "crb@x", "cr", "SEC-B")
    repo.claim_slot.return_value = True
    repo.create_booking.side_effect = lambda rid, sid: Booking(1, rid, sid)
    validator.is_free.return_value = True
    engine = AllocationEngine(repo, validator, notifier, clock=lambda: SUNDAY)

    booking = engine.submit(request())

    assert booking.slot_id == SLOT.id
    repo.available_slots.assert_called_once_with("2026-10-25")


def test_submit_queues_request_when_no_slot():
    repo, notifier = Mock(), Mock()
    repo.add_request.side_effect = lambda r: r
    repo.available_slots.return_value = []
    engine = AllocationEngine(repo, Mock(), notifier, clock=lambda: SUNDAY)
    assert engine.submit(request()) is None
    notifier.send.assert_called_once_with(3, ANY)
    assert "queued" in notifier.send.call_args[0][1]
