"""Builder pattern (Creational) for BookingRequest objects.

An "Any Room" request and a "Specific Room" request need different
parameters. The builder lets callers set only what they need and
validates the combination once, in build().
"""
from ..models import BookingRequest


class BuilderError(ValueError):
    """Raised when a request cannot be built from the given parts."""


class BookingRequestBuilder:
    def __init__(self):
        self._requester_id = None
        self._section = None
        self._course = "Makeup class"
        self._kind = None
        self._room_id = None

    def requested_by(self, user_id):
        self._requester_id = user_id
        return self

    def for_section(self, section):
        self._section = (section or "").strip()
        return self

    def for_course(self, course):
        if course and course.strip():
            self._course = course.strip()
        return self

    def any_room(self):
        self._kind = "any"
        self._room_id = None
        return self

    def specific_room(self, room_id):
        self._kind = "specific"
        self._room_id = room_id
        return self

    def build(self):
        if self._requester_id is None:
            raise BuilderError("A request must have a requester.")
        if not self._section:
            raise BuilderError("A request must name the section.")
        if self._kind is None:
            raise BuilderError("Choose 'any room' or a specific room.")
        if self._kind == "specific" and self._room_id is None:
            raise BuilderError("A specific-room request needs a room.")
        return BookingRequest(
            requester_id=self._requester_id,
            section=self._section,
            course=self._course,
            kind=self._kind,
            room_id=self._room_id,
        )
