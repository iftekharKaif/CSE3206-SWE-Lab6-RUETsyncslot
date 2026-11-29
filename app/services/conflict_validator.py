"""Module 4: Conflict Validator.

A section cannot get a makeup class at a time when it already has a
class, unless that class has itself been cancelled on that date.
"""
from datetime import date as Date


def weekday_name(iso_date):
    return Date.fromisoformat(iso_date).strftime("%A")


class ConflictValidator:
    def __init__(self, repo):
        self.repo = repo

    def is_free(self, section, iso_date, period):
        entry = self.repo.routine_for_section(section, weekday_name(iso_date), period)
        if entry is not None:
            if not self.repo.is_cancelled(entry.id, iso_date):
                return False  # regular class is still running
        if self.repo.booking_exists_for_section(section, iso_date, period):
            return False  # already has a makeup class at that time
        return True
