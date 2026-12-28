import logging
from functools import wraps
from PySide6.QtCore import Qt, QSettings, QSize
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QInputDialog, QLabel, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget, QSizePolicy,
)
from .projects import LANGUAGES, Project
from .tasks import ImportPages, Recognize
from PySide6.QtWidgets import QDialog, QProgressDialog
from .theme import stylesheet
from .youtube import Planner
from .director_ui import Director
from .artwork_ui import ArtworkStudio


def guarded(fn):
    @wraps(fn)
    def run(self, *args):
        try:
            return fn(self, *args)
        except Exception as error:
            logging.error("%s_failed_%s", fn.__name__, type(error).__name__)
            QMessageBox.warning(self, "Could not complete action", str(error))
            return False
    return run


def button(title, callback, primary=False):
    widget = QPushButton(title)
    if primary:
        widget.setObjectName("primary")
    widget.clicked.connect(lambda: callback())
    return widget


def group(*items, horizontal=False):
    box = QWidget()
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(12)
    for item in items:
        if item is None:
            layout.addStretch()
        else:
            layout.addWidget(item)
    return box


def row(*items):
    return group(*items, horizontal=True)


class Preview(QLabel):
    source = None

    def display(self, page):
        if page is None:
            self.source = None
            self.setText("Add a story page to preview it")
            return
        self.source = QPixmap()
        self.source.loadFromData(page.thumbnail)
        self.fit()

    def fit(self):
        if self.source:
            self.setPixmap(self.source.scaled(self.contentsRect().size(),
                Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()


class Studio(QMainWindow):
    def __init__(self, library):
        super().__init__()
        self.library = library
        self.project = self.job = None
        self.dirty = False
        self.settings = QSettings(str(library.database.path.parent / "studio.ini"),
                                  QSettings.Format.IniFormat)
        self.resize(1120, 740)
        self.setWindowTitle("Katha AI Studio")
        self.setAcceptDrops(True)
        self.nav = QListWidget()
        self.nav.setFixedWidth(196)
        self.nav.addItems(["Dashboard", "My Projects", "Upload Story", "Story Editor",
                           "Characters", "Scenes", "Voice Studio", "Video Studio",
                           "YouTube Planner", "Story Director", "Settings"])
        for index in (6, 7):
            item = self.nav.item(index)
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            item.setToolTip("Coming in a later phase")
        self.heading = QLabel()
        self.heading.setObjectName("title")
        brand = QLabel("Katha AI Studio")
        brand.setObjectName("brand")
        self.current = QLabel("No project open")
        self.current.setWordWrap(True)
        self.language = QComboBox()
        self.language.addItems(LANGUAGES)
        self.save_button = button("Save project", self.save, True)
        self.save_button.setShortcut("Ctrl+S")
        self.stack = QStackedWidget()
        self.recent = QListWidget()
        self.history = QListWidget()
        for view, hint in [(self.recent, "Recent projects"), (self.history, "All projects")]:
            view.itemDoubleClicked.connect(lambda item: self.open_project(item))
            self.stack.addWidget(group(
                QLabel("Start with photos or write your story from scratch."),
                row(button("+  New project", self.create, True), None,
                    button("Duplicate", lambda v=view: self.open_project(v.currentItem(), True)),
                    button("Open project", lambda v=view: self.open_project(v.currentItem()))),
                QLabel(hint), view))
        self.pages = QListWidget()
        self.pages.setIconSize(QSize(56, 68))
        self.pages.setMaximumWidth(300)
        self.pages.currentRowChanged.connect(self.preview_page)
        self.preview = Preview()
        self.preview.setObjectName("preview")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(220, 180)
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self.stack.addWidget(group(
            row(button("Add photos", self.choose, True), QLabel("or drop JPG / PNG files here"), None,
                button("Edit story →", lambda: self.nav.setCurrentRow(3))),
            row(self.pages, self.preview),
            row(button("Move up", lambda: self.move_page(-1)),
                button("Move down", lambda: self.move_page(1)),
                button("Remove page", lambda: self.move_page(0)), None,
                button("Extract text", self.start_ocr, True))))
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("Type or paste your story here…")
        self.count = QLabel()
        self.ocr_mode = QComboBox()
        self.ocr_mode.addItems(["Auto", "Project language"])
        self.stack.addWidget(group(row(QLabel("OCR language"), self.ocr_mode, None,
                                       button("Extract all pages", self.start_ocr, True)),
                                   self.editor, self.count))
        self.progress = QProgressBar()
        self.progress.hide()
        body = group(row(brand, None, button("+  New project", self.create)),
                     row(self.nav, group(self.heading,
                         row(self.current, None, QLabel("Language"), self.language, self.save_button),
                         self.stack, self.progress)))
        body.layout().setContentsMargins(22, 18, 22, 18)
        self.setCentralWidget(body)
        self.editor.textChanged.connect(self.changed)
        self.language.currentTextChanged.connect(self.changed)
        self.planner = Planner(self.editor, self.language)
        self.planner.changed.connect(self.changed)
        self.director = Director(self)
        self.artwork = ArtworkStudio(self)
        self.stack.addWidget(self.artwork)
        self.stack.addWidget(self.planner)
        self.stack.addWidget(self.director)
        self.theme = QComboBox()
        self.theme.addItems(["Light", "Dark"])
        self.theme.setCurrentText(self.settings.value("theme", "Light"))
        self.theme.currentTextChanged.connect(self.apply_theme)
        path = QLabel(str(library.database.path.parent))
        path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path.setWordWrap(True)
        self.stack.addWidget(group(QLabel("Appearance"), self.theme, QLabel("Local workspace"),
                                   path, QLabel("Local by default   •   Cloud requires approval"), None))
        self.nav.currentRowChanged.connect(self.navigate)
        self.apply_theme()
        self.refresh()
        self.mark(False)
        self.nav.setCurrentRow(0)

    def apply_theme(self):
        self.settings.setValue("theme", self.theme.currentText())
        self.setStyleSheet(stylesheet(self.theme.currentIndex() == 1))

    def navigate(self, index):
        self.heading.setText(self.nav.item(index).text())
        self.stack.setCurrentIndex({4: 4, 5: 4, 8: 5, 9: 6, 10: 7}.get(index, index))
        if index in (4, 5):
            self.artwork.tabs.setCurrentIndex(index - 4)
            self.artwork.refresh_scenes()
        if index == 9:
            self.director.refresh()
        if index == 8:
            self.planner.refresh()

    def refresh(self):
        rows = self.library.history()
        for view, entries in [(self.history, rows), (self.recent, rows[:5])]:
            view.clear()
            for key, name, lang, date in entries:
                item = QListWidgetItem(f"{name}   ·   {lang}   ·   {date}", view)
                item.setData(Qt.ItemDataRole.UserRole, key)
            if entries:
                view.setCurrentRow(0)
            else:
                QListWidgetItem("Your saved projects will appear here.", view).setFlags(
                    Qt.ItemFlag.NoItemFlags)

    def mark(self, dirty):
        self.dirty = dirty
        active = self.project is not None
        for control in [self.language, self.save_button, self.nav.item(2), self.nav.item(3),
                        self.nav.item(4), self.nav.item(5), self.nav.item(8), self.nav.item(9)]:
            if isinstance(control, QListWidgetItem):
                control.setFlags((Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                                 if active else Qt.ItemFlag.NoItemFlags)
            else:
                control.setEnabled(active)
        if active:
            self.current.setText(self.project.name[:45] + ("  •  Unsaved" if dirty else "  •  Saved"))
        self.count.setText(f"{self.editor.document().characterCount()-1} characters")

    def changed(self):
        plan = self.director.plan
        if plan.get("approved") and plan.get("source") != self.director.brief().key:
            plan["approved"] = False
        if self.nav.currentRow() == 9:
            self.director.refresh()
        self.mark(True)

    @guarded
    def save(self):
        self.project.story = self.editor.toPlainText()
        self.project.youtube = self.planner.draft()
        self.project.director = self.director.plan
        self.project.artwork = self.artwork.plan
        self.project.language = self.language.currentText()
        self.library.save(self.project)
        self.mark(False)
        self.refresh()
        self.statusBar().showMessage("Saved locally", 3000)
        logging.info("project_saved")
        return True

    def can_leave(self):
        if not self.dirty:
            return True
        b = QMessageBox.StandardButton
        choice = QMessageBox.question(self, "Unsaved changes", "Save this project first?",
                                      b.Save | b.Discard | b.Cancel, b.Save)
        return choice == b.Discard or (choice == b.Save and self.save())

    @guarded
    def create(self):
        name, ok = QInputDialog.getText(self, "New project", "Project name")
        if ok and not name.strip():
            raise ValueError("Enter a project name.")
        if ok and self.can_leave():
            project = Project(name.strip())
            self.library.save(project)
            self.activate(project)

    @guarded
    def open_project(self, item, duplicate=False):
        key = item.data(Qt.ItemDataRole.UserRole) if item else None
        if not key:
            raise ValueError("Create or select a project first.")
        if self.can_leave():
            project = self.library.load(key)
            if duplicate:
                project.id = None
                project.name += " (copy)"
                self.library.save(project)
            self.activate(project)

    def activate(self, project):
        self.project = project
        self.language.setCurrentText(project.language)
        self.editor.setPlainText(project.story)
        self.planner.restore(project.youtube, project.name)
        self.director.restore(project.director)
        self.artwork.restore(project.artwork)
        self.render_pages(0)
        self.mark(False)
        self.refresh()
        self.nav.setCurrentRow(2)

    def render_pages(self, selected):
        self.pages.clear()
        for number, page in enumerate(self.project.pages, 1):
            pix = QPixmap()
            pix.loadFromData(page.thumbnail)
            QListWidgetItem(QIcon(pix), f"{number}   {page.filename}", self.pages)
        self.pages.setCurrentRow(selected)
        self.preview_page(self.pages.currentRow())

    def preview_page(self, index):
        self.preview.display(self.project.pages[index] if index >= 0 else None)

    def move_page(self, delta):
        pages = self.project.pages
        index = self.pages.currentRow()
        target = index + delta
        if index >= 0 and 0 <= target < len(pages):
            page = pages.pop(index)
            if delta:
                pages.insert(target, page)
            self.render_pages(min(target, len(pages)-1))
            self.mark(True)

    def choose(self):
        self.import_pages(QFileDialog.getOpenFileNames(
            self, "Choose photos", "", "Photos (*.jpg *.jpeg *.png)")[0])

    def dragEnterEvent(self, event):
        if self.project and not self.job and event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.import_pages([url.toLocalFile() for url in event.mimeData().urls()])
        event.acceptProposedAction()

    def import_pages(self, paths):
        if not paths or self.job or not self.project:
            return
        self.job = ImportPages(paths)
        self.progress.setRange(0, len(paths))
        self.progress.setValue(0)
        self.progress.show()
        self.centralWidget().setEnabled(False)
        self.job.progress.connect(self.progress.setValue)
        self.job.finished.connect(self.finish_import)
        self.job.start()

    def finish_import(self):
        job, self.job = self.job, None
        self.centralWidget().setEnabled(True)
        self.progress.hide()
        if job.error:
            logging.warning("import_failed")
            QMessageBox.warning(self, "No pages added", job.error)
            return
        start = len(self.project.pages)
        self.project.pages.extend(job.pages)
        self.nav.setCurrentRow(2)
        self.render_pages(start)
        self.mark(True)

    def start_ocr(self):
        if self.job or not self.project:
            return
        if not self.project.pages:
            QMessageBox.information(self, "No pages", "Add photos in Upload Story first.")
            return
        mode = self.language.currentText() if self.ocr_mode.currentIndex() else "Auto"
        total = len(self.project.pages)
        self.job = Recognize(self.library.database, self.project.pages, mode)
        self.busy = QProgressDialog(f"Reading {total} pages locally · {mode}",
                                    "Cancel", 0, total, self)
        self.busy.setWindowModality(Qt.WindowModality.WindowModal)
        self.busy.setAutoClose(False)
        self.busy.setAutoReset(False)
        self.busy.canceled.connect(self.job.requestInterruption)
        self.centralWidget().setEnabled(False)
        self.job.progress.connect(self.busy.setValue)
        self.job.finished.connect(self.finish_ocr)
        self.busy.show()
        self.job.start()

    def finish_ocr(self):
        job, self.job = self.job, None
        cancelled = self.busy.wasCanceled()
        self.busy.reset()
        self.busy.deleteLater()
        self.centralWidget().setEnabled(True)
        if cancelled:
            self.statusBar().showMessage("OCR cancelled", 3000)
            return
        if job.error:
            logging.warning("ocr_failed")
            QMessageBox.warning(self, "OCR failed", job.error)
            return
        if not any(job.results):
            QMessageBox.information(self, "No text found",
                                    "Try a sharper, upright photo or select Project language.")
            return
        logging.info("ocr_completed")
        self.review_ocr(job.results, job.language)

    def review_ocr(self, results, language):
        dialog = QDialog(self)
        dialog.setWindowTitle("Review extracted text")
        dialog.resize(740, 560)
        layout = QVBoxLayout(dialog)
        choice = QComboBox()
        choice.addItems(LANGUAGES)
        choice.setCurrentText(language or self.language.currentText())
        layout.addWidget(row(QLabel("Suggested language" if language else
                                    "Language uncertain · confirm before applying"), choice))
        missing = [str(i) for i, text in enumerate(results, 1) if not text]
        if missing:
            label = QLabel("No text on pages " + ", ".join(missing))
            label.setWordWrap(True)
            layout.addWidget(label)
        draft = QPlainTextEdit()
        draft.setPlainText("\n\n".join(results))
        layout.addWidget(draft)
        layout.addWidget(row(button("Cancel", dialog.reject), None,
                             button("Replace story", lambda: dialog.done(1)),
                             button("Append to story", lambda: dialog.done(2), True)))
        action = dialog.exec()
        if action and draft.toPlainText().strip():
            self.nav.setCurrentRow(3)
            self.language.setCurrentText(choice.currentText())
            if action == 2 and self.editor.toPlainText():
                self.editor.appendPlainText("\n" + draft.toPlainText())
            else:
                self.editor.selectAll()
                self.editor.insertPlainText(draft.toPlainText())
            self.mark(True)
        dialog.deleteLater()

    def closeEvent(self, event):
        if self.job or not self.can_leave():
            event.ignore()
        else:
            event.accept()
