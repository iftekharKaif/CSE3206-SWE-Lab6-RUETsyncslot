"""Application configuration for RUET SyncSlot."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))

# Working days and class periods of the CSE department routine.
# Edit these two lists if the department routine changes.
WORKING_DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]
PERIODS = {
    1: "08:00-08:50",
    2: "08:50-09:40",
    3: "09:40-10:30",
    4: "10:50-11:40",
    5: "11:40-12:30",
    6: "12:30-01:20",
    7: "02:30-05:00",
}


class Config:
    SECRET_KEY = os.environ.get("SYNCSLOT_SECRET", "dev-secret-change-me")
    DATABASE = os.environ.get(
        "SYNCSLOT_DB", os.path.join(BASE_DIR, "instance", "syncslot.db")
    )
    TESTING = False
    EMAIL_GATEWAY = None  # None -> ConsoleEmailGateway is used


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"
