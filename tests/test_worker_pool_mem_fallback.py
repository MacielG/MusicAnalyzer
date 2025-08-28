import time
from src.tasks import worker_pool as wp


def test_submit_functions_per_task_mem_fallback():
    # Inicializar pool com um limite de memória específico
    wp.shutdown_pool()
    wp.init_pool(max_workers=2, mem_limit_bytes=256 * 1024 * 1024)
    # Chamar submit_functions pedindo per_task_mem diferente -> deve cair para run_with_limit sequencial
    args = [(1,), (2,), (3,)]
    # usar função top-level picklable do módulo
    res = wp.submit_functions(wp._internal_inc, args, per_task_mem=128 * 1024 * 1024, timeout_per_task=2.0)
    assert isinstance(res, dict)
    assert res[0] == 2
    assert res[1] == 3
    assert res[2] == 4
    wp.shutdown_pool()
