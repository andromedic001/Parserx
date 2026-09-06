"""Background operations communicate with Tk exclusively through a queue."""
import contextlib
import io
import threading

class ProgressStream(io.TextIOBase):
    def __init__(self, events):
        self.events = events
        self.buffer = ""

    def write(self, text):
        self.buffer += text
        if "\n" in self.buffer or "\r" in self.buffer:
            lines = self.buffer.replace("\r", "\n").split("\n")
            self.buffer = lines.pop()
            for line in lines:
                if line.strip():
                    self.events.put(("progress", line.strip()))
        return len(text)

    def flush(self):
        if self.buffer.strip():
            self.events.put(("progress", self.buffer.strip()))
        self.buffer = ""


def start_task(operation, events):
    def worker():
        try:
            with contextlib.redirect_stdout(ProgressStream(events)):
                result = operation()
            events.put(('done', result))
        except Exception as error:
            events.put(('error', error))
    threading.Thread(target=worker, daemon=True).start()
