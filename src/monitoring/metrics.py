"""Módulo de métricas Prometheus (opcional).
Se prometheus_client não estiver instalado, as chamadas são no-op.
"""
import os
import threading
try:
    from prometheus_client import start_http_server, Gauge, Counter
    PROM_AVAILABLE = True
except Exception:
    PROM_AVAILABLE = False

_server_started = False

if PROM_AVAILABLE:
    TASKS_STARTED = Counter('music_analyzer_tasks_started_total', 'Total de tarefas iniciadas')
    TASKS_COMPLETED = Counter('music_analyzer_tasks_completed_total', 'Total de tarefas completadas com sucesso')
    TASKS_FAILED = Counter('music_analyzer_tasks_failed_total', 'Total de tarefas que falharam')
    ECO_MODE = Counter('music_analyzer_eco_mode_activated_total', 'Número de ativações de eco_mode')
    TASKS_IN_PROGRESS = Gauge('music_analyzer_tasks_in_progress', 'Tarefas atualmente em execução')
    RAM_PERCENT = Gauge('music_analyzer_ram_percent', 'Uso de RAM percentual')
    WORKERS_GAUGE = Gauge('music_analyzer_workers', 'Número de workers usados')


def _safe_start_server(port: int = 8000):
    global _server_started
    if not PROM_AVAILABLE:
        return
    if _server_started:
        return
    # start_http_server é bloqueante em alguns ambientes? Não, ele retorna.
    try:
        start_http_server(port)
        _server_started = True
    except Exception:
        # se falhar, marcar como não iniciado
        _server_started = False


def start_metrics_server(port: int = None):
    """Inicia servidor de métricas em background.
    Port padrão pode ser sobrescrito pela env MUSIC_ANALYZER_PROM_PORT.
    """
    if not PROM_AVAILABLE:
        return
    if port is None:
        try:
            port = int(os.environ.get('MUSIC_ANALYZER_PROM_PORT', '8000'))
        except Exception:
            port = 8000
    # start in background thread to avoid blocking
    t = threading.Thread(target=_safe_start_server, args=(port,), daemon=True)
    t.start()


def inc_task_started():
    if not PROM_AVAILABLE:
        return
    TASKS_STARTED.inc()
    TASKS_IN_PROGRESS.inc()


def inc_task_completed():
    if not PROM_AVAILABLE:
        return
    TASKS_COMPLETED.inc()
    TASKS_IN_PROGRESS.dec()


def inc_task_failed():
    if not PROM_AVAILABLE:
        return
    TASKS_FAILED.inc()
    try:
        TASKS_IN_PROGRESS.dec()
    except Exception:
        pass


def inc_eco_mode():
    if not PROM_AVAILABLE:
        return
    ECO_MODE.inc()


def set_ram_percent(pct: float):
    if not PROM_AVAILABLE:
        return
    try:
        RAM_PERCENT.set(float(pct))
    except Exception:
        pass


def set_workers(n: int):
    if not PROM_AVAILABLE:
        return
    try:
        WORKERS_GAUGE.set(int(n))
    except Exception:
        pass
