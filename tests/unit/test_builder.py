"""TDD tests for the Builder pattern (written before builder.py).

Black-box design: equivalence partitions for the request kind
(any / specific / none) and for required fields (present / missing).
"""
import pytest

from app.services.builder import BookingRequestBuilder, BuilderError


def test_builds_any_room_request():
    req = BookingRequestBuilder().requested_by(5).for_section("CSE-22-A").any_room().build()
    assert req.kind == "any"
    assert req.room_id is None
    assert req.section == "CSE-22-A"
    assert req.status == "pending"


def test_builds_specific_room_request():
    req = (BookingRequestBuilder().requested_by(2).for_section("CSE-22-B")
           .for_course("CSE 3206").specific_room(4).build())
    assert (req.kind, req.room_id, req.course) == ("specific", 4, "CSE 3206")


def test_default_course_used_when_blank():
    req = BookingRequestBuilder().requested_by(1).for_section("A").for_course("  ").any_room().build()
    assert req.course == "Makeup class"


def test_switching_to_any_room_clears_room():
    req = BookingRequestBuilder().requested_by(1).for_section("A").specific_room(3).any_room().build()
    assert req.room_id is None


@pytest.mark.parametrize("builder, message", [
    (BookingRequestBuilder().for_section("A").any_room(), "requester"),
    (BookingRequestBuilder().requested_by(1).any_room(), "section"),
    (BookingRequestBuilder().requested_by(1).for_section("   ").any_room(), "section"),
    (BookingRequestBuilder().requested_by(1).for_section("A"), "any room"),
    (BookingRequestBuilder().requested_by(1).for_section("A").specific_room(None), "needs a room"),
])
def test_invalid_requests_are_rejected(builder, message):
    with pytest.raises(BuilderError, match=message):
        builder.build()
