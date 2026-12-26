import logging
import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from .config import HOME, setup
from .database import Database
from .projects import Library
from .ui import Studio


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Katha AI Studio")
    try:
        setup()
        window = Studio(Library(Database(HOME / "projects.sqlite3")))
        window.show()
        logging.info("studio_started")
    except Exception as error:
        QMessageBox.critical(None, "Cannot start Katha AI Studio", str(error))
        return 1
    if "--smoke" in sys.argv:
        QTimer.singleShot(1500, window.close)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
