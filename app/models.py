"""Plain data objects shared by the repository and the services."""
from dataclasses import dataclass
from typing import Optional


@dataclass
class User:
    id: int
    username: str
    full_name: str
    email: str
    role: str
    section: Optional[str] = None


@dataclass
class Room:
    id: int
    name: str
    kind: str


@dataclass
class RoutineEntry:
    id: int
    day: str
    period: int
    room_id: int
    section: str
    course: str
    teacher_id: Optional[int] = None


@dataclass
class FreedSlot:
    id: int
    routine_id: int
    date: str  # ISO format YYYY-MM-DD
    period: int
    room_id: int
    status: str = "available"


@dataclass
class BookingRequest:
    requester_id: int
    section: str
    course: str
    kind: str  # "any" or "specific"
    room_id: Optional[int] = None
    id: Optional[int] = None
    status: str = "pending"
    created_at: Optional[str] = None


@dataclass
class Booking:
    id: int
    request_id: int
    slot_id: int
