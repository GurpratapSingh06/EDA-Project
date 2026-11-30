"""
Replay Process Manager for Streamlit Live Operations & CLI.
Safely starts, stops, and inspects the Kafka historical replay producer subprocess.
"""

import json
import os
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

import psutil

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import STREAMING_DIR

STATE_DIR = STREAMING_DIR / "state"
PID_FILE = STATE_DIR / "producer.pid"
PRODUCER_STATUS_FILE = STATE_DIR / "producer_status.json"
SPARK_STATUS_FILE = STATE_DIR / "spark_status.json"


def _is_pid_alive(pid: int) -> bool:
    try:
        proc = psutil.Process(pid)
        return proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
    except Exception:
        return False


def get_replay_status() -> Dict[str, Any]:
    """Read actual producer and Spark state files; never fabricates metrics."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    running = False
    pid = None
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            running = _is_pid_alive(pid)
            if not running:
                PID_FILE.unlink(missing_ok=True)
                pid = None
        except Exception:
            pid = None

    producer_state: Dict[str, Any] = {"status": "IDLE", "produced_count": 0}
    if PRODUCER_STATUS_FILE.exists():
        try:
            producer_state = json.loads(PRODUCER_STATUS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass

    spark_state: Dict[str, Any] = {"status": "OFFLINE"}
    if SPARK_STATUS_FILE.exists():
        try:
            spark_state = json.loads(SPARK_STATUS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass

    return {
        "producer_running": running,
        "producer_pid": pid,
        "producer": producer_state,
        "spark": spark_state,
    }


def start_replay(speed_eps: float = 100.0, limit: int = 5000) -> Dict[str, Any]:
    """Launch kafka_producer.py as a detached background process."""
    current = get_replay_status()
    if current["producer_running"]:
        return {"started": False, "message": f"Replay already running (PID {current['producer_pid']})."}

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    script = STREAMING_DIR / "kafka_producer.py"
    cmd = [sys.executable, str(script), "--speed", str(speed_eps), "--limit", str(limit)]
    kwargs: Dict[str, Any] = {
        "cwd": str(ROOT),
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **kwargs)
    PID_FILE.write_text(str(proc.pid), encoding="utf-8")
    return {"started": True, "pid": proc.pid, "message": f"Started historical replay (PID {proc.pid})."}


def stop_replay() -> Dict[str, Any]:
    """Gracefully terminate the running kafka_producer.py process."""
    if not PID_FILE.exists():
        return {"stopped": False, "message": "No active replay process found."}
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
        if _is_pid_alive(pid):
            proc = psutil.Process(pid)
            proc.terminate()
            proc.wait(timeout=5)
        PID_FILE.unlink(missing_ok=True)
        return {"stopped": True, "message": f"Stopped replay process (PID {pid})."}
    except Exception as exc:
        PID_FILE.unlink(missing_ok=True)
        return {"stopped": False, "message": f"Cleanup completed with warning: {exc}"}
