import time
import os
import pytest

from src.tasks import worker_pool as wp


def test_init_and_shutdown_pool():
    # apenas garantir que init/shutdown não levantam exceção
    wp.init_pool(max_workers=1, mem_limit_bytes=50 * 1024 * 1024)
    wp.shutdown_pool()


def test_run_with_limit_timeout():
    # use module-level helper safe for pickling
    # should timeout and raise RuntimeError
    with pytest.raises(RuntimeError):
        wp.run_with_limit(wp._internal_sleep, (2,), mem_limit=10 * 1024 * 1024, timeout=0.5)


def test_submit_functions_with_pool_results():
    # initialize pool to use persistent executor path
    wp.init_pool(max_workers=2, mem_limit_bytes=50 * 1024 * 1024)

    # use module-level function _internal_inc which increments a single int
    args = [(2,), (6,), (10,)]
    res_map = wp.submit_functions(wp._internal_inc, args_list=args, per_task_mem=10 * 1024 * 1024, timeout_per_task=2.0)
    assert isinstance(res_map, dict)
    # ensure all results present and correct (None indicates failure)
    for i, pair in enumerate(args):
        assert res_map[i] == pair[0] + 1
    wp.shutdown_pool()
import time
from src.tasks import worker_pool as wp


def test_init_and_submit():
    wp.init_pool(max_workers=2, mem_limit_bytes=128 * 1024 * 1024)
    res = wp.submit_functions(wp._internal_echo, [(1,), (2,)])
    assert res[0] == 1
    assert res[1] == 2


def test_submit_handles_exceptions():
    wp.init_pool(max_workers=2)
    res = wp.submit_functions(wp._internal_raise, [(None,), (None,)])
    assert res[0] is None and res[1] is None


def test_run_with_limit_timeout():
    start = time.time()
    try:
        wp.run_with_limit(wp._internal_sleep, (2,), mem_limit=None, timeout=0.5)
        assert False, "should have timed out"
    except RuntimeError:
        assert (time.time() - start) < 2.0


def test_fallback_sequential():
    # shutdown pool to force fallback
    wp.shutdown_pool()
    res = wp.submit_functions(wp._internal_inc, [(1,), (2,), (3,)])
    assert res[0] == 2 and res[1] == 3 and res[2] == 4
