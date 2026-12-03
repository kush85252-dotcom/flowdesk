"""Flowdesk application entry point."""
import sys
from PySide6.QtWidgets import QApplication
from flowdesk.database import Database
from flowdesk.settings_manager import SettingsManager
from flowdesk.window import MainWindow

def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Flowdesk")
    app.setOrganizationName("Ternel Studios")
    app.setApplicationVersion("0.3.0")
    settings = SettingsManager()
    database = Database()
    database.initialize()
    window = MainWindow(database, settings)
    window.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
