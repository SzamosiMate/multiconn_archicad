from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event

import pytest

from multiconn_archicad.orchestration.system.thread_utils import EXECUTOR, PrestartedThreadPoolExecutor

pytestmark = pytest.mark.unit

WORKERS = 4


def _make_idle_count_stale(executor):
    """Submit a task after a worker saw the empty queue, but before it counted itself idle."""
    semaphore = executor._idle_semaphore
    count_idle = semaphore.release
    saw_empty_queue, resume = Event(), Event()

    def delayed_count(n=1):
        semaphore.release = count_idle  # Only delay one worker.
        saw_empty_queue.set()
        assert resume.wait(timeout=5)
        count_idle(n)

    semaphore.release = delayed_count
    try:
        executor.submit(int)
        assert saw_empty_queue.wait(timeout=5)
        in_the_gap = executor.submit(int)
    finally:
        resume.set()
    in_the_gap.result(timeout=5)


def _all_workers_overlap(executor, timeout):
    """Report whether max_workers tasks can run at the same time."""
    everyone = Barrier(WORKERS + 1)
    futures = [executor.submit(everyone.wait) for _ in range(WORKERS)]
    try:
        everyone.wait(timeout=timeout)
        return True
    except Exception:
        return False
    finally:
        everyone.abort()
        for future in futures:
            future.exception(timeout=5)


@pytest.mark.parametrize(
    "executor_type, overlaps",
    [
        # The standard pool documents the defect. If this case fails, Python has fixed it
        # and PrestartedThreadPoolExecutor may no longer be needed.
        (ThreadPoolExecutor, False),
        (PrestartedThreadPoolExecutor, True),
    ],
)
def test_stale_idle_count_does_not_hold_back_a_task(executor_type, overlaps):
    with executor_type(max_workers=WORKERS) as executor:
        _make_idle_count_stale(executor)
        assert _all_workers_overlap(executor, timeout=5 if overlaps else 0.5) is overlaps


def test_concurrent_first_submissions_start_each_worker_once():
    callers = Barrier(WORKERS)

    with PrestartedThreadPoolExecutor(max_workers=WORKERS) as executor, ThreadPoolExecutor(WORKERS) as pool:

        def first_submission(value):
            callers.wait(timeout=5)
            return executor.submit(lambda: value).result(timeout=5)

        assert list(pool.map(first_submission, range(WORKERS))) == list(range(WORKERS))
        assert len(executor._threads) == WORKERS


def test_shared_executor_prestarts_its_workers():
    assert isinstance(EXECUTOR, PrestartedThreadPoolExecutor)
