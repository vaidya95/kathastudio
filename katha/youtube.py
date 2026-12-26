"""Offline planning for manual YouTube uploads."""
from math import ceil
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

FORMATS = ["Vertical · 1080 × 1920", "Square · 1080 × 1080", "Wide · 1920 × 1080"]


def estimate(words, rate, seconds, layout):
    short = layout != FORMATS[2] and seconds <= 180
    kind = "YouTube Short" if short else "Standard video"
    budget = seconds * rate // 60
    length = ceil(words * 60 / rate)
    message = f"{kind}   •   {words} words   •   ~{length}s spoken   •   Target {budget} words"
    if words > budget:
        message += f"   •   Trim about {words - budget} words"
    if short and seconds > 60:
        message += "\nShorts over 60s with an active Content ID claim are blocked globally."
    return message


class Planner(QWidget):
    changed = Signal()

    def __init__(self, editor, language):
        super().__init__()
        self.editor = editor
        self.language = language
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        def line(*widgets):
            strip = QHBoxLayout()
            for widget in widgets:
                strip.addWidget(widget)
            layout.addLayout(strip)

        self.format = QComboBox()
        self.format.addItems(FORMATS)
        self.duration = QSpinBox()
        self.duration.setRange(1, 86400)
        self.duration.setSuffix(" sec")
        self.rate = QSpinBox()
        self.rate.setRange(40, 300)
        self.rate.setSuffix(" wpm")
        line(QLabel("Format"), self.format, QLabel("Target"), self.duration,
             QLabel("Reading pace"), self.rate)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.title = QLineEdit()
        self.title.setPlaceholderText("Give your story a title")
        self.description = QPlainTextEdit()
        self.description.setPlaceholderText("Introduce your story. Add credits and relevant hashtags.")
        self.counts = QLabel()
        copy_title = QPushButton("Copy title")
        copy_description = QPushButton("Copy description")
        copy_title.clicked.connect(lambda: QApplication.clipboard().setText(self.title.text()))
        copy_description.clicked.connect(
            lambda: QApplication.clipboard().setText(self.description.toPlainText()))
        line(QLabel("Title"), self.title, copy_title)
        layout.addWidget(self.description, 1)
        line(self.counts, copy_description)
        self.audience = QComboBox()
        self.audience.addItems(["Decide before uploading", "Made for kids", "Not made for kids"])
        self.export = QPushButton("Export upload notes")
        self.export.setObjectName("primary")
        self.export.clicked.connect(self.write_notes)
        line(QLabel("Audience"), self.audience, self.export)
        self.reminder = QLabel("Before uploading, check permissions for the story, images and audio. "
                               "Review captions, audience and altered content settings in YouTube Studio.")
        self.reminder.setWordWrap(True)
        layout.addWidget(self.reminder)
        for signal in (self.title.textChanged, self.description.textChanged,
                       self.format.currentIndexChanged, self.duration.valueChanged,
                       self.rate.valueChanged, self.audience.currentIndexChanged):
            signal.connect(self.edited)

    def edited(self):
        self.refresh()
        self.changed.emit()

    def restore(self, draft, name):
        self.title.setText(draft.get("title", name))
        self.description.setPlainText(draft.get("description", ""))
        self.duration.setValue(draft.get("seconds", 60))
        self.rate.setValue(draft.get("rate", 120))
        self.format.setCurrentText(draft.get("format", FORMATS[0]))
        self.audience.setCurrentIndex(draft.get("audience", 0))
        self.refresh()

    def draft(self):
        return dict(title=self.title.text(), description=self.description.toPlainText(),
                    seconds=self.duration.value(), rate=self.rate.value(),
                    format=self.format.currentText(), audience=self.audience.currentIndex())

    def refresh(self):
        draft = self.draft()
        self.summary.setText(estimate(len(self.editor.toPlainText().split()), draft["rate"],
                                      draft["seconds"], draft["format"]))
        title, description = draft["title"], draft["description"]
        valid = bool(title.strip()) and len(title) <= 100 and len(description) <= 5000
        counts = f"Title {len(title)}/100   •   Description {len(description)}/5000"
        self.counts.setText(counts if valid else counts + "   •   Check length or missing title")
        self.export.setEnabled(valid)

    def notes(self):
        d = self.draft()
        return (f"Title\n{d['title']}\n\nDescription\n{d['description']}\n\n"
                f"Private planning notes\n{self.language.currentText()} · {d['format']} · "
                f"{d['seconds']}s · {d['rate']} wpm\n{self.summary.text()}\n"
                f"Audience — {self.audience.currentText()}\n{self.reminder.text()}\n")

    def write_notes(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export upload notes", "youtube-notes.txt",
                                               "Text files (*.txt)")
        if path:
            try:
                Path(path).write_text(self.notes(), encoding="utf-8")
            except OSError as error:
                QMessageBox.warning(self, "Cannot write notes", str(error))
