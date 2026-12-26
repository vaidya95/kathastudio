import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication, QInputDialog
from katha.database import Database
from katha.projects import Library, Project, read_page
from katha.ui import Studio


@pytest.fixture
def library(tmp_path):
    return Library(Database(tmp_path / "test.sqlite3"))


@pytest.mark.parametrize("language", ["Marathi", "Hindi", "English"])
def test_story(library, language):
    project = Project("Story", language, "एक गोष्ट\nएक कहानी\nA story")
    library.save(project)
    assert library.load(project.id) == project


def test_validation(library, tmp_path):
    with pytest.raises(ValueError):
        library.save(Project(" "))
    path = tmp_path / "bad.png"
    path.write_bytes(b"bad")
    with pytest.raises(ValueError):
        read_page(path)
    with pytest.raises(ValueError):
        read_page(tmp_path / "file.txt")
    assert not library.history()


def test_window(library, monkeypatch, tmp_path):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(QInputDialog, "getText", lambda *args: ("Book", True))
    window = Studio(library)
    window.show()
    app.processEvents()
    window.create()
    paths = [tmp_path / name for name in ["a.jpeg", "b.png", "c.jpg"]]
    for path in paths:
        Image.new("RGB", (100, 200), "blue").save(path)
    window.import_pages(paths)
    deadline = time.monotonic() + 10
    while window.job and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.01)
    assert not window.job
    assert not window.preview.pixmap().isNull()
    window.move_page(1)
    window.move_page(0)
    window.nav.setCurrentRow(3)
    window.language.setCurrentText("Hindi")
    window.editor.setPlainText("एक कहानी")
    assert window.dirty and window.save()
    window.theme.setCurrentIndex(1)
    window.close()
    for path in paths:
        path.unlink()
    other = Studio(library)
    other.show()
    other.open_project(other.history.item(0))
    assert other.theme.currentText() == "Dark"
    assert other.language.currentText() == "Hindi"
    assert other.editor.toPlainText() == "एक कहानी"
    assert [p.filename for p in other.project.pages] == ["b.png", "c.jpg"]
    assert not other.preview.pixmap().isNull()
    other.open_project(other.history.item(0), True)
    other.editor.clear()
    assert other.save()
    assert len(library.history()) == 2
    assert library.load(window.project.id).story == "एक कहानी"
    other.close()
