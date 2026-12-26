import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog
from katha.database import Database
from katha.projects import Library, Project
from katha.ui import Studio
from katha.youtube import FORMATS, estimate


def test_format_boundaries():
    for layout in FORMATS[:2]:
        assert "Short" in estimate(200, 120, 180, layout)
        assert "Standard" in estimate(200, 120, 181, layout)
        assert "claim" not in estimate(20, 120, 60, layout)
        assert "claim" in estimate(20, 120, 61, layout)
    assert "Standard" in estimate(10, 120, 30, FORMATS[2])
    assert "Trim about 10 words" in estimate(130, 120, 60, FORMATS[0])


def test_planner(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    library = Library(Database(tmp_path / "projects.db"))
    window = Studio(library)
    window.activate(Project("कथा", story="Private script"))
    window.nav.setCurrentRow(8)
    panel = window.planner
    assert window.stack.currentWidget() is panel
    panel.title.setText("x" * 101)
    assert not panel.export.isEnabled()
    panel.title.setText("एक छोटी गोष्ट")
    panel.description.setPlainText("Hello")
    panel.duration.setValue(90)
    panel.audience.setCurrentIndex(1)
    assert window.dirty and panel.export.isEnabled()
    assert window.save()
    key = window.project.id
    window.activate(Project("Other"))
    assert panel.duration.value() == 60
    window.activate(library.load(key))
    assert panel.duration.value() == 90 and panel.audience.currentIndex() == 1
    path = tmp_path / "notes.txt"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
    panel.write_notes()
    text = path.read_text(encoding="utf-8")
    assert "एक छोटी गोष्ट" in text and "Private script" not in text
    window.close()
