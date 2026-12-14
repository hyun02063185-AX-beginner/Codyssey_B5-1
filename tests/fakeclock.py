"""Deterministic time source for Store tests."""


class FakeClock:
    """A manually advanced clock that counts reads."""

    def __init__(self, start=1000.0):
        """Start at a fixed time with zero reads."""
        self.now = float(start)
        self.calls = 0

    def __call__(self):
        """Return the current time and record one read."""
        self.calls += 1
        return self.now

    def advance(self, seconds):
        """Advance time without recording a read."""
        self.now += seconds
