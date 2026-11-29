"""Composition root: wires the services together (grows with each module)."""
from dataclasses import dataclass

from .cancellation import CancellationService


@dataclass
class Services:
    repo: object
    cancellation: CancellationService


def build_services(repo, gateway=None):
    return Services(repo, CancellationService(repo))
