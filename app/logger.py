"""
Signify Platform Central Logging Mechanism.
Provides structured multi-channel logging for server lifecycle, Raspberry Pi edge streaming,
MediaPipe vision landmark extraction, ML inference, and client-side debug events.
Writes to rotating file logs/signify.log, console output, and in-memory ring buffer for live UI inspection.
"""

import os
import sys
import time
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from typing import Dict, Any, List, Optional
from collections import deque

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "signify.log")


class InMemoryLogBuffer(logging.Handler):
    """Ring buffer log handler retaining recent structured log records for live UI inspection."""
    def __init__(self, capacity: int = 500):
        super().__init__()
        self.capacity = capacity
        self.buffer = deque(maxlen=capacity)
        self._seq = 0

    def emit(self, record: logging.LogRecord):
        try:
            self._seq += 1
            entry = {
                "id": self._seq,
                "timestamp": datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                "time_iso": datetime.fromtimestamp(record.created).isoformat(),
                "created": record.created,
                "level": record.levelname,
                "component": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "funcName": record.funcName,
                "line": record.lineno
            }
            self.buffer.append(entry)
        except Exception:
            self.handleError(record)

    def get_logs(
        self,
        limit: int = 100,
        min_level: Optional[str] = None,
        component: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        level_values = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        min_val = level_values.get((min_level or "DEBUG").upper(), logging.DEBUG)

        results = []
        for entry in reversed(self.buffer):
            e_val = level_values.get(entry["level"], logging.INFO)
            if e_val < min_val:
                continue
            if component and component.lower() not in entry["component"].lower():
                continue
            results.append(entry)
            if len(results) >= limit:
                break
        return results

    def clear(self):
        self.buffer.clear()


# Global in-memory handler
memory_buffer_handler = InMemoryLogBuffer(capacity=1000)

# Formatter
log_formatter = logging.Formatter(
    fmt="[%(asctime)s.%(msecs)03d] [%(levelname)-7s] [%(name)-18s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
memory_buffer_handler.setFormatter(log_formatter)

# Root Signify logger
root_logger = logging.getLogger("signify")
root_logger.setLevel(logging.DEBUG)

# Rotating File Handler (10 MB per file, max 5 backup rotations)
file_handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=10 * 1024 * 1024,
    backupCount=5,
    encoding="utf-8"
)
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(log_formatter)

# Console Stream Handler
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(log_formatter)

# Attach handlers if not already attached
if not root_logger.handlers:
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(memory_buffer_handler)


def get_signify_logger(sub_name: Optional[str] = None) -> logging.Logger:
    """Returns a namespaced logger under the 'signify' hierarchy."""
    if sub_name:
        return logging.getLogger(f"signify.{sub_name}")
    return root_logger


# Pre-configured domain loggers
logger_server = get_signify_logger("server")
logger_edge = get_signify_logger("edge")
logger_recognizer = get_signify_logger("recognizer")
logger_telemetry = get_signify_logger("telemetry")
logger_db = get_signify_logger("database")
logger_client = get_signify_logger("client")


def log_step(component: str, step_name: str, message: str, level: str = "INFO", **extra):
    """Logs a discrete workflow step with structured metadata."""
    logger = get_signify_logger(component)
    lvl = getattr(logging, level.upper(), logging.INFO)
    extra_str = f" | {extra}" if extra else ""
    logger.log(lvl, f"[{step_name}] {message}{extra_str}")


def get_recent_logs(limit: int = 100, min_level: Optional[str] = None, component: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns recent log entries from memory buffer."""
    return memory_buffer_handler.get_logs(limit=limit, min_level=min_level, component=component)


def add_client_log(level: str, component: str, message: str, details: Optional[Dict[str, Any]] = None):
    """Injects a frontend client debug log into the central logging system."""
    lvl = getattr(logging, (level or "INFO").upper(), logging.INFO)
    det_str = f" | details={details}" if details else ""
    logger_client.log(lvl, f"[{component}] {message}{det_str}")


def clear_system_logs():
    """Clears the in-memory log buffer."""
    memory_buffer_handler.clear()
    logger_server.info("[LOGS_CLEARED] In-memory system log buffer cleared by user request.")
