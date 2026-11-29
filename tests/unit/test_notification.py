"""Notification tests: the e-mail gateway (network) and the DB are mocked."""
from unittest.mock import Mock

from app.models import User
from app.services.cancellation import CancellationService
from app.services.notification import (ClassCancelledNotifier,
                                       ConsoleEmailGateway, EmailGateway,
                                       GatewayError, NotificationService)
from tests.conftest import SUNDAY

USER = User(4, "cr_a", "CR A", "cra@cse.ruet.ac.bd", "cr", "CSE-22-A")


def make(gateway=None, user=USER):
    repo = Mock()
    repo.get_user.return_value = user
    gateway = gateway or Mock(spec=EmailGateway)
    return NotificationService(repo, gateway), repo, gateway


def test_message_is_stored_and_emailed():
    service, repo, gateway = make()
    assert service.send(4, "Room allocated") is True
    repo.add_notification.assert_called_once_with(4, "Room allocated")
    gateway.send.assert_called_once_with("cra@cse.ruet.ac.bd", "Room allocated")


def test_gateway_failure_keeps_in_app_copy():
    gateway = Mock(spec=EmailGateway)
    gateway.send.side_effect = GatewayError("SMTP down")
    service, repo, _ = make(gateway)
    assert service.send(4, "Room allocated") is False
    repo.add_notification.assert_called_once()


def test_unknown_user_is_not_emailed():
    service, _, gateway = make(user=None)
    assert service.send(42, "hello") is False
    gateway.send.assert_not_called()


def test_console_gateway_logs(caplog):
    caplog.set_level("INFO", logger="syncslot.notify")
    ConsoleEmailGateway().send("a@b", "hi")
    assert "EMAIL to a@b: hi" in caplog.text


def test_class_cancelled_notifier_messages_the_section_cr(world):
    notifier = Mock()
    subject = CancellationService(world.repo, clock=lambda: SUNDAY)
    subject.attach(ClassCancelledNotifier(world.repo, notifier))
    subject.cancel_class(world.repo.get_user(world.teacher), world.a_p1, "2026-10-25")
    notifier.send.assert_called_once()
    user_id, message = notifier.send.call_args[0]
    assert user_id == world.cr_a
    assert "CSE 3201" in message and "cancelled" in message
