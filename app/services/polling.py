"""Polling notifier (proposal, PR #6): checks the database for freed slots every 30 s."""
import threading
import time


class PollingNotifier:
    def __init__(self, repo, engine, interval=30):
        self.repo, self.engine, self.interval = repo, engine, interval
        self._seen = set()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            for slot in self.repo.available_slots(time.strftime("%Y-%m-%d")):
                if slot.id not in self._seen:
                    self._seen.add(slot.id)
                    self.engine.on_slot_freed(slot)
            time.sleep(self.interval)
