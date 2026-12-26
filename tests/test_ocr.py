import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QImage, QPainter, QFont, QFontDatabase
from PySide6.QtWidgets import QApplication, QDialog
from katha.database import Database
from katha.projects import Library, Project, read_page
from katha.ocr import extract, detect
from katha.ui import Studio


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    assert QFontDatabase.addApplicationFont(os.path.join(os.environ["WINDIR"], "Fonts", "Nirmala.ttc")) >= 0
    return instance


def sample(tmp_path, text):
    path = tmp_path / "page.png"
    image = QImage(1800, 420, QImage.Format.Format_RGB32)
    image.fill(0xffffffff)
    painter = QPainter(image)
    font = QFont("Nirmala UI")
    font.setPixelSize(58)
    painter.setFont(font)
    for y in [100, 210, 320]:
        painter.drawText(50, y, text)
    painter.end()
    assert image.save(str(path))
    return read_page(path)


@pytest.mark.parametrize("language,text,word", [
    ("Marathi", "एकदा एका गावात एक छोटी मुलगी होती आणि ती आनंदी होती", "एक"),
    ("Hindi", "एक गाँव में एक लड़की थी और वह बहुत खुश थी", "एक"),
    ("English", "The little bird flew across the blue sky", "bird"),
])
def test_real_ocr(app, tmp_path, language, text, word):
    page = sample(tmp_path, text)
    db = Database(tmp_path / "db.sqlite")
    Library(db).save(Project("test", pages=[page]))
    for mode in (language, "Auto"):
        result, = extract(db, [page], mode, lambda n: None, lambda: False)
        assert word in result
        assert text in result
        assert detect(result) == language
    with db.connect() as conn:
        assert conn.execute("SELECT count(*) FROM ocr_cache").fetchone()[0] == 2


def test_review(app, tmp_path, monkeypatch):
    window = Studio(Library(Database(tmp_path / "db.sqlite")))
    window.activate(Project("test", story="Original"))
    for action, expected in [(0, "Original"), (2, "Original\n\nNew"), (1, "New")]:
        monkeypatch.setattr(QDialog, "exec", lambda self: action)
        window.review_ocr(["New"], "English")
        assert window.editor.toPlainText() == expected
        assert window.dirty == bool(action)
    window.editor.undo()
    assert window.editor.toPlainText() == "Original\n\nNew"
    window.save()
    window.close()


def test_worker_reopens_cached_pages_in_order(app, tmp_path, monkeypatch):
    import time
    from katha import ocr
    library = Library(Database(tmp_path / "db.sqlite"))
    project = Project("test", pages=[sample(tmp_path, "The little bird flew across the blue sky"),
                                     sample(tmp_path, "The yellow cat slept on a green chair")])
    library.save(project)
    window = Studio(library)
    reviews = []
    monkeypatch.setattr(window, "review_ocr", lambda texts, lang: reviews.append(texts))
    for index in range(2):
        window.activate(library.load(project.id))
        if index:
            monkeypatch.setattr(ocr, "prepare", lambda data: pytest.fail("Uncached page"))
            window.move_page(1)
        window.start_ocr()
        deadline = time.monotonic() + 15
        while window.job and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(.01)
        assert not window.job
        assert "bird" in reviews[index][index]
        assert "cat" in reviews[index][1-index]
    window.save()
    window.close()
