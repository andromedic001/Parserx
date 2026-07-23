import time
from collections import deque


class GmailQuotaLimiter:
    def __init__(
        self,
        max_units: int = 5400,
        window_seconds: float = 60.0
    ):
        self.max_units = max_units
        self.window_seconds = window_seconds
        self.usage = deque()
        self.used_units = 0

    def _remove_expired_usage(self) -> None:
        current_time = time.monotonic()

        while self.usage:
            request_time, units = self.usage[0]

            if current_time - request_time < self.window_seconds:
                break

            self.usage.popleft()
            self.used_units -= units

    def acquire(self, required_units: int) -> None:
        if required_units > self.max_units:
            raise ValueError(
                f"One operation requires {required_units} units, "
                f"but the limiter maximum is {self.max_units}."
            )

        while True:
            self._remove_expired_usage()

            if self.used_units + required_units <= self.max_units:
                self.usage.append(
                    (time.monotonic(), required_units)
                )
                self.used_units += required_units
                return

            oldest_request_time, _ = self.usage[0]

            elapsed = time.monotonic() - oldest_request_time
            wait_seconds = self.window_seconds - elapsed + 0.05

            print(
                f"\nGmail quota window is nearly full. "
                f"Waiting {wait_seconds:.1f} seconds..."
            )

            time.sleep(wait_seconds)