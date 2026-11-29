"""Integration tests: FCFS engine + real ConflictValidator + in-memory SQLite."""
from unittest.mock import Mock

from app.models import BookingRequest, FreedSlot
from app.services.allocation import AllocationEngine, FCFSQueues
from app.services.conflict_validator import ConflictValidator
from tests.conftest import SUNDAY


def make_engine(world):
    notifier = Mock()
    engine = AllocationEngine(world.repo, ConflictValidator(world.repo), notifier,
                              clock=lambda: SUNDAY)
    return engine, notifier


def free_slot(world, routine_id):
    entry = world.repo.get_routine(routine_id)
    return world.repo.add_freed_slot(routine_id, "2026-10-25", entry.period,
                                     entry.room_id, world.teacher)


def test_fcfs_older_request_wins_across_both_queues(world):
    engine, _ = make_engine(world)
    first = engine.submit(BookingRequest(world.cr_b, "SEC-C", "Old any", "any"))
    second = engine.submit(BookingRequest(world.teacher, "SEC-D", "New specific", "specific",
                                          room_id=world.room))
    assert first is None and second is None          # both queued
    booking = engine.on_slot_freed(free_slot(world, world.a_p1))
    winner = world.repo.booking_on_slot(booking.slot_id)
    assert winner.course == "Old any"
    assert [r.course for r in engine.queues.specific_queue(world.room)] == ["New specific"]


def test_clashing_request_is_skipped_for_next_one(world):
    engine, _ = make_engine(world)
    engine.submit(BookingRequest(world.cr_b, "SEC-B", "B makeup", "any"))   # SEC-B busy at P1
    engine.submit(BookingRequest(world.cr_a, "SEC-C", "C makeup", "any"))
    booking = engine.on_slot_freed(free_slot(world, world.a_p1))
    assert world.repo.booking_on_slot(booking.slot_id).section == "SEC-C"
    assert [r.section for r in engine.queues.any_queue()] == ["SEC-B"]


def test_section_whose_class_was_cancelled_can_use_slot(world):
    engine, _ = make_engine(world)
    free_slot(world, world.b_p1)                       # SEC-B's own P1 class cancelled
    engine.on_slot_freed(free_slot(world, world.a_p1))  # nobody waiting yet
    booking = engine.submit(BookingRequest(world.cr_b, "SEC-B", "B makeup", "any"))
    assert booking is not None


def test_specific_request_waits_for_its_room(world):
    engine, _ = make_engine(world)
    engine.submit(BookingRequest(world.teacher, "SEC-C", "Lab work", "specific", room_id=world.lab))
    assert engine.on_slot_freed(free_slot(world, world.a_p1)) is None   # Room 301, not the lab
    assert engine.on_slot_freed(free_slot(world, world.a_p2)) is not None  # Lab 2 freed


def test_queues_merge_by_arrival_time(world):
    queues = FCFSQueues(world.repo)
    world.repo.add_request(BookingRequest(world.cr_a, "SEC-A", "1", "specific", world.room))
    world.repo.add_request(BookingRequest(world.cr_b, "SEC-B", "2", "any"))
    world.repo.add_request(BookingRequest(world.cr_b, "SEC-B", "3", "specific", world.lab))
    slot = FreedSlot(1, world.a_p1, "2026-10-25", 1, world.room)
    assert [r.course for r in queues.candidates_for(slot)] == ["1", "2"]
