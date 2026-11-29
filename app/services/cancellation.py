"""Module 3: Manual Cancellation + Observer pattern (Behavioral).

CancellationService is the Subject. When a class is cancelled it
publishes the freed slot to every attached observer, e.g. the
AllocationEngine (which fills the slot from the queues) and the
ClassCancelledNotifier in notification.py (which tells the affected CRs).
"""
from abc import ABC, abstractmethod
from datetime import date as Date


class CancellationError(Exception):
    pass


class SlotObserver(ABC):
    @abstractmethod
    def on_slot_freed(self, slot):
        """Called when a routine slot becomes free."""


class SlotSubject:
    def __init__(self):
        self._observers = []

    def attach(self, observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer):
        self._observers.remove(observer)

    def notify_observers(self, slot):
        for observer in self._observers:
            observer.on_slot_freed(slot)


class CancellationService(SlotSubject):
    def __init__(self, repo, clock=Date.today):
        super().__init__()
        self.repo = repo
        self.clock = clock

    def cancel_class(self, user, routine_id, iso_date):
        entry = self.repo.get_routine(routine_id)
        if entry is None:
            raise CancellationError("Class not found in the routine.")
        if user.role not in ("teacher", "admin"):
            raise CancellationError("Only teachers or the admin can cancel a class.")
        if user.role == "teacher" and entry.teacher_id != user.id:
            raise CancellationError("You can only cancel your own classes.")
        if iso_date < self.clock().isoformat():
            raise CancellationError("You cannot cancel a class in the past.")
        if Date.fromisoformat(iso_date).strftime("%A") != entry.day:
            raise CancellationError(f"This class is held on {entry.day}, not on that date.")
        if self.repo.is_cancelled(routine_id, iso_date):
            raise CancellationError("This class is already cancelled for that date.")

        slot = self.repo.add_freed_slot(routine_id, iso_date, entry.period,
                                        entry.room_id, user.id)
        self.notify_observers(slot)
        return slot

