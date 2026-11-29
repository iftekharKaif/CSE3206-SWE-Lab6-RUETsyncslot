"""Integration tests: Repository against a real (in-memory) SQLite database."""
import sqlite3

import pytest

from app.models import BookingRequest


def test_login_checks_password_hash(world):
    assert world.repo.check_login("cr_a", "pw").section == "SEC-A"
    assert world.repo.check_login("cr_a", "wrong") is None
    assert world.repo.check_login("nobody", "pw") is None


def test_room_and_section_cannot_be_double_booked_in_routine(world):
    with pytest.raises(sqlite3.IntegrityError):
        world.repo.add_routine("Sunday", 1, world.room, "SEC-Z", "X", world.teacher)
    with pytest.raises(sqlite3.IntegrityError):
        world.repo.add_routine("Sunday", 1, world.lab, "SEC-A", "X", world.teacher)


def test_slot_can_be_claimed_only_once(world):
    slot = world.repo.add_freed_slot(world.a_p1, "2026-10-25", 1, world.room, world.teacher)
    assert world.repo.claim_slot(slot.id) is True
    assert world.repo.claim_slot(slot.id) is False
    assert world.repo.available_slots("2026-10-01") == []


def test_available_slots_are_chronological_and_skip_past(world):
    r = world.repo
    r.add_freed_slot(world.a_p2, "2026-10-25", 2, world.lab, world.teacher)
    r.add_freed_slot(world.a_p1, "2026-11-01", 1, world.room, world.teacher)
    r.add_freed_slot(world.a_p1, "2026-10-25", 1, world.room, world.teacher)
    r.add_freed_slot(world.a_p1, "2026-10-18", 1, world.room, world.teacher)
    got = [(s.date, s.period) for s in r.available_slots("2026-10-25")]
    assert got == [("2026-10-25", 1), ("2026-10-25", 2), ("2026-11-01", 1)]


def test_booking_lookup_by_section(world):
    r = world.repo
    req = r.add_request(BookingRequest(world.cr_b, "SEC-B", "M", "any"))
    slot = r.add_freed_slot(world.a_p2, "2026-10-25", 2, world.lab, world.teacher)
    r.create_booking(req.id, slot.id)
    r.mark_fulfilled(req.id)
    assert r.booking_exists_for_section("SEC-B", "2026-10-25", 2)
    assert not r.booking_exists_for_section("SEC-B", "2026-10-25", 3)
    assert r.booking_for_request(req.id).id == slot.id
    assert r.requests_of_user(world.cr_b)[0].status == "fulfilled"
    assert r.pending_requests("any") == []


def test_notifications_unread_counter(world):
    r = world.repo
    r.add_notification(world.cr_a, "one")
    r.add_notification(world.cr_a, "two")
    assert r.unread_count(world.cr_a) == 2
    r.mark_all_read(world.cr_a)
    assert r.unread_count(world.cr_a) == 0
    assert [n["message"] for n in r.notifications_of(world.cr_a)] == ["two", "one"]
