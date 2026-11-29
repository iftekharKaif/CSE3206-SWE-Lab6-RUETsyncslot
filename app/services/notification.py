"""Module 5: Automated Notification System.

Every message is stored in the database (in-app inbox) and also sent
through an external gateway (e-mail). The gateway is an external
dependency, so tests replace it with a mock.
"""
import logging

from .cancellation import SlotObserver

log = logging.getLogger("syncslot.notify")


class GatewayError(Exception):
    """The external messaging service failed."""


class EmailGateway:
    """Interface for an external e-mail / SMS service."""

    def send(self, to_address, message):  # pragma: no cover - interface
        raise NotImplementedError


class ConsoleEmailGateway(EmailGateway):
    """Development gateway: writes the e-mail to the log instead of sending it."""

    def send(self, to_address, message):
        log.info("EMAIL to %s: %s", to_address, message)


class NotificationService:
    def __init__(self, repo, gateway):
        self.repo = repo
        self.gateway = gateway

    def send(self, user_id, message):
        self.repo.add_notification(user_id, message)
        user = self.repo.get_user(user_id)
        if user is None:
            return False
        try:
            self.gateway.send(user.email, message)
        except GatewayError as exc:
            # The in-app copy is already saved, so the user is not lost.
            log.warning("E-mail to %s failed: %s", user.email, exc)
            return False
        return True


class ClassCancelledNotifier(SlotObserver):
    """Observer: tells the CRs of the affected section that their class is off."""

    def __init__(self, repo, notifier):
        self.repo = repo
        self.notifier = notifier

    def on_slot_freed(self, slot):
        entry = self.repo.get_routine(slot.routine_id)
        for cr in self.repo.users_of_section(entry.section, role="cr"):
            self.notifier.send(
                cr.id,
                f"{entry.course} on {slot.date} (period {slot.period}) has been cancelled.",
            )
