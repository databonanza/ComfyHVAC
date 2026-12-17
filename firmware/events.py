"""Bounded event history, with flash writes rate-limited to one per minute."""
from store import load, save


class Events:
    def __init__(self):
        try:
            self.items = load("events.json")
            if not isinstance(self.items, list):
                self.items = []
        except (OSError, ValueError):
            self.items = []
        self.last_write = -60
        self.pending = []
        self.previous = None

    def observe(self, code, now, utc=None):
        if code != self.previous:
            self.previous = code
            self.pending.append({"event": code, "utc": utc, "uptime_s": now})
            self.pending = self.pending[-32:]
        if self.pending and now - self.last_write >= 60:
            updated = (self.items + self.pending)[-32:]
            self.last_write = now
            try:
                save("events.json", updated)
                self.items = updated
                self.pending = []
            except OSError:
                pass

    def recent(self):
        return (self.items + self.pending)[-32:]
