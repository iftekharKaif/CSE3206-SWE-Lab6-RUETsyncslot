"""Module 2: Smart FCFS Allocation Engine.

* FCFSQueues        - the dual queue ("any room" + one queue per specific room)
* AllocationProcess - Template Method (Behavioral): fixed booking lifecycle
                      authenticate -> validate_clash -> execute_allocation -> notify
* AllocationEngine  - Observer of CancellationService; fills freed slots
"""
import heapq
from abc import ABC, abstractmethod
from datetime import date as Date

from .cancellation import SlotObserver


class FCFSQueues:
    """Two logical queues kept in the booking_requests table."""

    def __init__(self, repo):
        self.repo = repo

    def any_queue(self):
        return self.repo.pending_requests("any")

    def specific_queue(self, room_id):
        return self.repo.pending_requests("specific", room_id)

    def candidates_for(self, slot):
        """Requests that may take this slot, oldest first (First-Come, First-Served)."""
        return list(heapq.merge(self.any_queue(), self.specific_queue(slot.room_id),
                                key=lambda r: (r.created_at, r.id)))


class AllocationProcess(ABC):
    """Template Method: run() fixes the order of the booking steps."""

    ALLOWED_ROLES = ("teacher", "cr")

    def __init__(self, repo, validator, notifier):
        self.repo = repo
        self.validator = validator
        self.notifier = notifier

    def run(self, request, slot):
        """The template method. Subclasses must not override it."""
        if not self.authenticate(request):
            return None
        if not self.validate_clash(request, slot):
            return None
        booking = self.execute_allocation(request, slot)
        if booking is not None:
            self.notify(request, slot)
        return booking

    # ----- steps -----
    def authenticate(self, request):
        user = self.repo.get_user(request.requester_id)
        return user is not None and user.role in self.ALLOWED_ROLES

    def validate_clash(self, request, slot):
        return self.room_matches(request, slot) and self.validator.is_free(
            request.section, slot.date, slot.period)

    @abstractmethod
    def room_matches(self, request, slot):
        """Hook: decides whether this kind of request accepts the slot's room."""

    def execute_allocation(self, request, slot):
        if not self.repo.claim_slot(slot.id):  # someone else took it first
            return None
        booking = self.repo.create_booking(request.id, slot.id)
        self.repo.mark_fulfilled(request.id)
        return booking

    def notify(self, request, slot):
        room = self.repo.room_name(slot.room_id)
        self.notifier.send(
            request.requester_id,
            f"Request #{request.id} fulfilled: {room} on {slot.date}, period {slot.period} "
            f"for {request.section} ({request.course}).",
        )


class AnyRoomAllocation(AllocationProcess):
    def room_matches(self, request, slot):
        return True


class SpecificRoomAllocation(AllocationProcess):
    def room_matches(self, request, slot):
        return slot.room_id == request.room_id


class AllocationEngine(SlotObserver):
    def __init__(self, repo, validator, notifier, clock=Date.today):
        self.repo = repo
        self.notifier = notifier
        self.clock = clock
        self.queues = FCFSQueues(repo)
        self.processes = {
            "any": AnyRoomAllocation(repo, validator, notifier),
            "specific": SpecificRoomAllocation(repo, validator, notifier),
        }

    def submit(self, request):
        """Store a new request and try to serve it at once from free slots."""
        request = self.repo.add_request(request)
        process = self.processes[request.kind]
        for slot in self.repo.available_slots(self.clock().isoformat()):
            booking = process.run(request, slot)
            if booking is not None:
                return booking
        self.notifier.send(request.requester_id,
                           f"Request #{request.id} is queued. You will be notified "
                           f"when a matching slot is freed.")
        return None

    def on_slot_freed(self, slot):
        """Observer callback: give the slot to the oldest request that fits."""
        for request in self.queues.candidates_for(slot):
            booking = self.processes[request.kind].run(request, slot)
            if booking is not None:
                return booking
        return None
