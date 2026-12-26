from PySide6.QtCore import QThread, Signal
from .projects import read_page


class Recognize(QThread):
    progress = Signal(int)

    def __init__(self, database, pages, mode):
        super().__init__()
        self.database = database
        self.pages = list(pages)
        self.mode = mode
        self.results = []
        self.language = None
        self.error = None

    def run(self):
        try:
            from .ocr import detect, extract
            self.results = extract(self.database, self.pages, self.mode,
                                   self.progress.emit, self.isInterruptionRequested)
            self.language = detect(" ".join(self.results)) if self.mode == "Auto" else self.mode
        except Exception as error:
            self.error = str(error) or "OCR failed. Check language files and photos."


class ImportPages(QThread):
    progress = Signal(int)

    def __init__(self, paths):
        super().__init__()
        self.paths = paths
        self.pages = []
        self.error = None

    def run(self):
        try:
            for count, path in enumerate(self.paths, 1):
                self.pages.append(read_page(path))
                self.progress.emit(count)
        except Exception as error:
            self.error = str(error)
