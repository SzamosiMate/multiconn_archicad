from concurrent.futures import Future, ThreadPoolExecutor
from threading import Event, Lock
from typing import Callable


class PrestartedThreadPoolExecutor(ThreadPoolExecutor):
    """A thread pool that starts all of its workers on the first submission.

    The standard pool grows on demand, guided by a count of idle workers. A worker sees the
    empty queue and raises that count in two separate steps. A task submitted in between is
    counted as if a worker were still free, so a later submission may not start a thread and
    waits behind a busy worker although the pool is below ``max_workers``. A pool that is
    already full never consults the count, so any free worker picks up a waiting task.
    """

    def __init__(self, max_workers: int, thread_name_prefix: str = "") -> None:
        super().__init__(max_workers=max_workers, thread_name_prefix=thread_name_prefix)
        self._worker_target = max_workers
        self._prestart_lock = Lock()
        self._prestarted = False

    def submit[**P, T](self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> Future[T]:
        if not self._prestarted:
            self._prestart()
        return super().submit(fn, *args, **kwargs)

    def _prestart(self) -> None:
        with self._prestart_lock:
            if self._prestarted:
                return
            # Every worker is held until all have started, so none can become idle and
            # each of these submissions has to start a new thread.
            release = Event()
            try:
                for _ in range(self._worker_target):
                    super().submit(release.wait)
                self._prestarted = True
            finally:
                release.set()


EXECUTOR = PrestartedThreadPoolExecutor(max_workers=25, thread_name_prefix="MultiConnWorker")
