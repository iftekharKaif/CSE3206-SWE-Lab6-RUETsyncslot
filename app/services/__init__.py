"""Composition root: wires the services together for one database connection."""
from dataclasses import dataclass

from .allocation import AllocationEngine
from .cancellation import CancellationService
from .conflict_validator import ConflictValidator
from .notification import (ClassCancelledNotifier, ConsoleEmailGateway,
                           NotificationService)


@dataclass
class Services:
    repo: object
    notifier: NotificationService
    validator: ConflictValidator
    engine: AllocationEngine
    cancellation: CancellationService


def build_services(repo, gateway=None):
    notifier = NotificationService(repo, gateway or ConsoleEmailGateway())
    validator = ConflictValidator(repo)
    engine = AllocationEngine(repo, validator, notifier)
    cancellation = CancellationService(repo)
    cancellation.attach(engine)                                   # observer 1
    cancellation.attach(ClassCancelledNotifier(repo, notifier))   # observer 2
    return Services(repo, notifier, validator, engine, cancellation)
