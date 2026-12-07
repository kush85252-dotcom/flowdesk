"""Centralized application, Qt, and uncaught-exception logging."""
from __future__ import annotations

import logging
import sys
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QtMsgType, QStandardPaths, qInstallMessageHandler


_CONFIGURED = False
_QT_HANDLER = None


def _log_directory() -> Path:
    location = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppLocalDataLocation
    )
    base = Path(location) if location else Path.home() / ".flowdesk"
    directory = base / "logs"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def configure_logging() -> Path:
    """Configure one rotating file log and a readable console stream."""
    global _CONFIGURED
    directory = _log_directory()
    log_path = directory / "flowdesk.log"
    if _CONFIGURED:
        return log_path

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        log_path, maxBytes=2 * 1024 * 1024, backupCount=4, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    root.handlers.clear()
    root.addHandler(file_handler)
    root.addHandler(console_handler)

    _install_qt_message_handler()
    _CONFIGURED = True
    return log_path


def _install_qt_message_handler() -> None:
    global _QT_HANDLER
    levels = {
        QtMsgType.QtDebugMsg: logging.DEBUG,
        QtMsgType.QtInfoMsg: logging.INFO,
        QtMsgType.QtWarningMsg: logging.WARNING,
        QtMsgType.QtCriticalMsg: logging.ERROR,
        QtMsgType.QtFatalMsg: logging.CRITICAL,
    }

    def qt_message_handler(message_type, context, message):
        category = getattr(context, "category", None) or "qt"
        function = getattr(context, "function", None) or "unknown"
        line = getattr(context, "line", 0) or 0
        logging.getLogger("flowdesk.qt").log(
            levels.get(message_type, logging.WARNING),
            "[%s:%s] %s",
            category,
            line,
            message,
        )

    _QT_HANDLER = qt_message_handler
    qInstallMessageHandler(_QT_HANDLER)


def install_exception_hooks() -> None:
    """Log uncaught main-thread and worker-thread Python exceptions."""
    logger = logging.getLogger("flowdesk.exceptions")

    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        logger.critical(
            "Uncaught main-thread exception",
            exc_info=(exc_type, exc_value, exc_traceback),
        )

    sys.excepthook = handle_exception

    if hasattr(threading, "excepthook"):
        def handle_thread_exception(args):
            logger.critical(
                "Uncaught exception in thread %s",
                args.thread.name if args.thread else "unknown",
                exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
            )
        threading.excepthook = handle_thread_exception
