"""Reject invalid samples, median-filter spikes and smooth valid readings."""
class TemperatureFilter:
    def __init__(self, offset=0, seconds=10):
        self.offset = offset
        self.seconds = seconds
        self.reset()

    def reset(self):
        self.samples = []
        self.value = None
        self.last = None

    def update(self, raw, now):
        if raw is None or not -20 <= raw <= 140:
            self.reset()
            return None
        raw += self.offset
        self.samples.append(raw)
        if len(self.samples) > 3:
            self.samples.pop(0)
        self.last = now
        if len(self.samples) < 3:
            return None
        median = sorted(self.samples)[1]
        if self.value is None or self.seconds == 0:
            self.value = median
        else:
            self.value += (median - self.value) / (self.seconds + 1)
        return self.value

    def current(self, now):
        if self.last is None or now - self.last > 10:
            self.reset()
            return None
        return self.value
