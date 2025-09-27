import threading
import time
from queue import Queue, Empty

class MainDispatcher:
    def __init__(self):
        self._q = Queue()
        self._stopping = False

    def post(self, fn, *args, **kwargs):
        """Call fn(*args, **kwargs) on the main thread."""
        self._q.put((fn, args, kwargs))

    def run_forever(self):
        """Run on the main thread: processes queued callbacks."""
        while not self._stopping:
            fn, args, kwargs = self._q.get()
            try:
                fn(*args, **kwargs)
            finally:
                self._q.task_done()

    def stop(self):
        self._stopping = True
        # Unblock run_forever
        self.post(lambda: None)