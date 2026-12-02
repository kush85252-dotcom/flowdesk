"""Flowdesk application entry point."""
import sys
from PySide6.QtWidgets import QApplication
from flowdesk.database import Database
from flowdesk.window import MainWindow

def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Flowdesk")
    app.setOrganizationName("Ternel Studios")
    app.setApplicationVersion("0.1.0")
    database = Database()
    database.initialize()
    window = MainWindow(database)
    window.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
