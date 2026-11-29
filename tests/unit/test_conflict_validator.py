"""Basis-path tests for ConflictValidator.is_free (see report, flow graph).

The database is replaced by a Mock, so only the decision logic is tested.
V(G) = 4  ->  four independent paths  ->  four test cases.
"""
from unittest.mock import Mock

from app.models import RoutineEntry
from app.services.conflict_validator import ConflictValidator, weekday_name

DATE = "2026-10-25"  # Sunday
CLASS = RoutineEntry(7, "Sunday", 1, 1, "SEC-A", "CSE 3201", 2)


def make_validator(entry=None, cancelled=False, booked=False):
    repo = Mock()
    repo.routine_for_section.return_value = entry
    repo.is_cancelled.return_value = cancelled
    repo.booking_exists_for_section.return_value = booked
    return ConflictValidator(repo), repo


def test_weekday_name():
    assert weekday_name(DATE) == "Sunday"


def test_path1_no_class_no_booking_is_free():
    validator, repo = make_validator(entry=None, booked=False)
    assert validator.is_free("SEC-A", DATE, 1) is True
    repo.routine_for_section.assert_called_once_with("SEC-A", "Sunday", 1)
    repo.is_cancelled.assert_not_called()


def test_path2_regular_class_running_is_busy():
    validator, repo = make_validator(entry=CLASS, cancelled=False)
    assert validator.is_free("SEC-A", DATE, 1) is False
    repo.booking_exists_for_section.assert_not_called()


def test_path3_own_class_cancelled_is_free():
    validator, repo = make_validator(entry=CLASS, cancelled=True, booked=False)
    assert validator.is_free("SEC-A", DATE, 1) is True
    repo.is_cancelled.assert_called_once_with(7, DATE)


def test_path4_existing_makeup_booking_is_busy():
    validator, _ = make_validator(entry=None, booked=True)
    assert validator.is_free("SEC-A", DATE, 1) is False
