"""Flowdesk application entry point."""
import sys
import logging

from PySide6.QtWidgets import QApplication

from flowdesk.database import Database
from flowdesk.logging_config import configure_logging, install_exception_hooks
from flowdesk.settings_manager import SettingsManager
from flowdesk.window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Flowdesk")
    app.setOrganizationName("Ternel Studios")
    app.setApplicationVersion("0.3.0")

    log_path = configure_logging()
    install_exception_hooks()
    logger = logging.getLogger("flowdesk")
    logger.info("Starting Flowdesk %s", app.applicationVersion())
    logger.info("Log file: %s", log_path)

    try:
        settings = SettingsManager()
        database = Database()
        database.initialize()
        window = MainWindow(database, settings)
        window.show()
        exit_code = app.exec()
        logger.info("Flowdesk exited with code %s", exit_code)
        return exit_code
    except Exception:
        logger.exception("Fatal error during application startup or shutdown")
        raise


if __name__ == "__main__":
    raise SystemExit(main())
