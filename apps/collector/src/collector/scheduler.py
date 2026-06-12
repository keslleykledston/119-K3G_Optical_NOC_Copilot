"""Scheduler placeholder — full APScheduler integration in MVP 1."""


class SchedulerPlaceholder:
    def __init__(self, interval_seconds: int = 60):
        self.interval_seconds = interval_seconds
        self.running = False

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False

    def describe(self) -> dict:
        return {
            "status": "placeholder",
            "interval_seconds": self.interval_seconds,
            "running": self.running,
            "message": "Scheduler will poll Smart API in MVP 1",
        }
