from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from multiconn_archicad.orchestration.system.thread_utils import EXECUTOR, PrestartedThreadPoolExecutor

pytestmark = pytest.mark.unit

WORKERS = 4


def test_stale_idle_count_does_not_hold_back_a_task():
    """
    Prove tasks run side by side even if the pool believes it has more idle workers than it does.
    A pool that grows on demand would start no thread here and run the tasks one by one.
    """
    everyone = Barrier(WORKERS + 1)

    with PrestartedThreadPoolExecutor(max_workers=WORKERS) as executor:
        executor.submit(int).result(timeout=5)
        # Set the wrong count directly: provoking the race itself would depend on thread timing.
        executor._idle_semaphore.release(WORKERS)
        for _ in range(WORKERS):
            executor.submit(everyone.wait)
        try:
            everyone.wait(timeout=5)
        finally:
            everyone.abort()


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
