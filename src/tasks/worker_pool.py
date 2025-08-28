import multiprocessing as mp
import os
import signal
import time
import resource as _resource
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Callable, Iterable, Any, Dict, List, Optional, Tuple
from src.monitoring import metrics

_EXECUTOR = None
_EXECUTOR_CTX = None
_EXECUTOR_MAX_WORKERS = None
_EXECUTOR_MEM_LIMIT = None


def _apply_rlimit(mem_limit_bytes: Optional[int]):
    # initializer for worker processes
    if mem_limit_bytes is None:
        return
    try:
        _resource.setrlimit(_resource.RLIMIT_AS, (int(mem_limit_bytes), int(mem_limit_bytes)))
    except Exception:
        # best-effort
        pass


def _worker_initializer(mem_limit_bytes: Optional[int]):
    """Aplicado dentro de cada processo worker: aplica limites, configura TF e opcionalmente pré-carrega modelos pesados."""
    # aplicar RLIMIT_AS
    try:
        if mem_limit_bytes is not None:
            _resource.setrlimit(_resource.RLIMIT_AS, (int(mem_limit_bytes), int(mem_limit_bytes)))
    except Exception:
        pass

    # reduzir threads e verbosidade de bibliotecas ML
    try:
        os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
        os.environ.setdefault('OMP_NUM_THREADS', '1')
        os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
        os.environ.setdefault('MKL_NUM_THREADS', '1')
        os.environ.setdefault('NUMEXPR_NUM_THREADS', '1')
    except Exception:
        pass

    # pré-carregar modelos pesados dentro do processo worker para evitar recargas por tarefa
    try:
        # import local module and set attributes there so audio_processor can reuse
        import src.core.audio_processor as ap
        # Preload Spleeter Separator when available
        if getattr(ap, '_PRELOADED_SPLEETER', None) is None:
            try:
                from spleeter.separator import Separator
                ap._PRELOADED_SPLEETER = Separator('spleeter:2stems')
            except Exception:
                ap._PRELOADED_SPLEETER = None
        # Mark basic_pitch preloaded flag (actual model load occurs in predict_and_save)
        if getattr(ap, '_PRELOADED_BASIC_PITCH', None) is None:
            ap._PRELOADED_BASIC_PITCH = True
    except Exception:
        pass


def init_pool(max_workers: Optional[int] = None, mem_limit_bytes: Optional[int] = None):
    """Inicializa um ProcessPoolExecutor persistente neste processo.

    É idempotente. Usa contexto 'spawn' para segurança em alguns ambientes.
    """
    global _EXECUTOR, _EXECUTOR_CTX, _EXECUTOR_MAX_WORKERS
    if _EXECUTOR is not None:
        return
    ctx = mp.get_context('spawn')
    # Allow env override
    if max_workers is None:
        try:
            max_workers = int(os.environ.get('MUSIC_ANALYZER_POOL_MAX_WORKERS', '0'))
            if max_workers <= 0:
                max_workers = None
        except Exception:
            max_workers = None

    _EXECUTOR_CTX = ctx
    _EXECUTOR_MAX_WORKERS = max_workers
    # If max_workers is None, executor will choose default
    _EXECUTOR = ProcessPoolExecutor(max_workers=max_workers, mp_context=ctx, initializer=_apply_rlimit, initargs=(mem_limit_bytes,))
    # guardar mem_limit para checagens posteriores
    global _EXECUTOR_MEM_LIMIT
    _EXECUTOR_MEM_LIMIT = mem_limit_bytes

    # start metrics server once per process when pool is initialized
    try:
        if getattr(metrics, 'start_metrics_server', None):
            # metrics.start_metrics_server should be idempotent; call in try/except
            metrics.start_metrics_server()
    except Exception:
        pass

    # register simple signal handlers to try to shutdown cleanly
    try:
        signal.signal(signal.SIGTERM, _signal_shutdown)
        signal.signal(signal.SIGINT, _signal_shutdown)
    except Exception:
        pass


def shutdown_pool(timeout: float = 5.0):
    global _EXECUTOR
    if _EXECUTOR is None:
        return
    try:
        _EXECUTOR.shutdown(wait=True)
    except Exception:
        try:
            _EXECUTOR.shutdown(wait=False)
        except Exception:
            pass
    _EXECUTOR = None


def _signal_shutdown(signum, frame):
    try:
        shutdown_pool()
    finally:
        # re-raise default behavior
        try:
            signal.signal(signum, signal.SIG_DFL)
        except Exception:
            pass
        os.kill(os.getpid(), signum)


def run_with_limit(fn: Callable, args: Tuple = (), mem_limit: Optional[int] = None, timeout: Optional[float] = 300.0) -> Any:
    """Executa função em processo filho com RLIMIT_AS e timeout seguro.

    Lança RuntimeError em falha/timeout.
    """
    ctx = mp.get_context('spawn')
    parent_conn, child_conn = ctx.Pipe()

    # Use module-level target to avoid pickling issues
    def _make_args():
        return (child_conn, fn, args, mem_limit)

    p = ctx.Process(target=_run_target, args=_make_args())
    p.start()
    child_conn.close()

    try:
        start = time.time()
        # poll until data available or timeout
        while True:
            if parent_conn.poll(0.5):
                ok, payload = parent_conn.recv()
                break
            if timeout is not None and (time.time() - start) > timeout:
                # timeout: try terminate and raise
                try:
                    p.terminate()
                except Exception:
                    pass
                p.join(2.0)
                raise RuntimeError('Timeout while running child process')
        p.join()
    except EOFError:
        p.join()
        raise RuntimeError('Child process closed pipe unexpectedly')
    finally:
        try:
            parent_conn.close()
        except Exception:
            pass

    if not ok:
        raise RuntimeError(payload)
    return payload


def _run_target(conn, fn, args, mem_limit):
    # aplicar limite no filho
    try:
        if mem_limit is not None:
            try:
                _resource.setrlimit(_resource.RLIMIT_AS, (int(mem_limit), int(mem_limit)))
            except Exception:
                pass
        res = fn(*args)
        conn.send((True, res))
    except Exception:
        import traceback

        try:
            conn.send((False, traceback.format_exc()))
        except Exception:
            pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


# Small internal helpers safe for multiprocessing pickling used by tests
def _internal_echo(x):
    return x


def _internal_inc(x):
    return x + 1


def _internal_sleep(seconds: float):
    import time
    time.sleep(seconds)
    return 'slept'


def _internal_raise(_x=None):
    raise RuntimeError('expected failure')


def submit_functions(fn: Callable, args_list: Iterable[Tuple], per_task_mem: Optional[int] = None, timeout_per_task: Optional[float] = 300.0, max_workers: Optional[int] = None) -> Dict[int, Any]:
    """Submete várias chamadas fn(*args) no executor shared; retorna dict index->result.

    Se o executor não estiver inicializado, roda sequencial com `run_with_limit`.
    """
    global _EXECUTOR
    results: Dict[int, Any] = {}
    args_seq = list(args_list)
    if not args_seq:
        return results

    # If no persistent executor, run sequentially using run_with_limit to enforce per-task memory/time limits
    if _EXECUTOR is None:
        for i, args in enumerate(args_seq):
            try:
                results[i] = run_with_limit(fn, args=args, mem_limit=per_task_mem, timeout=timeout_per_task)
            except Exception:
                results[i] = None
        return results

    # If caller requested a per-task memory limit that differs from the pool's configured limit,
    # we cannot enforce that per-task limit using the persistent executor initializer. Fall back
    # to sequential run_with_limit per task to guarantee RLIMIT_AS enforcement.
    if per_task_mem is not None and _EXECUTOR_MEM_LIMIT is not None and per_task_mem != _EXECUTOR_MEM_LIMIT:
        for i, args in enumerate(args_seq):
            try:
                results[i] = run_with_limit(fn, args=args, mem_limit=per_task_mem, timeout=timeout_per_task)
            except Exception:
                results[i] = None
        return results

    # Submit to persistent executor; map failures to None so caller can handle
    futures = {}
    for i, args in enumerate(args_seq):
        try:
            futures[_EXECUTOR.submit(fn, *args)] = i
        except Exception:
            results[i] = None

    for fut in as_completed(list(futures.keys())):
        idx = futures[fut]
        try:
            if timeout_per_task is not None:
                results[idx] = fut.result(timeout=timeout_per_task)
            else:
                results[idx] = fut.result()
        except Exception:
            results[idx] = None
    return results
