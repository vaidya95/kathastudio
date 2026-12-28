import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication, QInputDialog
from katha.database import Database
from katha.projects import Library, Project, read_page
from katha.artwork import compose_prompt, scene_key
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


def test_artwork_persistence_and_prompt_composition(library):
    scene = {"narration": "Mira enters the forest.", "dialogue": "",
             "prompt": "A child walks between tall trees."}
    project = Project("Illustrated story", story="Mira enters the forest.",
                      director={"characters": "Mira", "scenes": [scene]},
                      artwork={
                          "style": "Storybook watercolor",
                          "style_notes": "Warm afternoon light.",
                          "characters": [{"id": "mira", "name": "Mira",
                                          "appearance": "Short dark hair, yellow coat."}],
                          "scene_prompts": {scene_key(scene): "Mira follows a path."},
                      })
    library.save(project)
    loaded = library.load(project.id)
    assert loaded.artwork == project.artwork
    result = compose_prompt(loaded.artwork, dict(
        scene, prompt=loaded.artwork["scene_prompts"][scene_key(scene)]))
    assert "Storybook watercolor" in result
    assert "Short dark hair, yellow coat." in result
    assert "Mira follows a path." in result


def test_artwork_studio_navigation_and_scene_binding(library):
    app = QApplication.instance() or QApplication([])
    first = {"narration": "Mira enters.", "dialogue": "", "prompt": "A forest path."}
    second = {"narration": "Mira finds a bird.", "dialogue": "", "prompt": "A bird in a tree."}
    project = Project("Illustrated story", director={"title": "Forest",
                      "summary": "Mira finds a bird.", "characters": "Mira",
                      "locations": "forest", "scenes": [first, second]},
                      artwork={"style": "Ink and wash", "characters": [],
                               "scene_prompts": {scene_key(first): "The old forest path."}})
    library.save(project)
    window = Studio(library)
    window.activate(library.load(project.id))
    window.nav.setCurrentRow(5)
    assert window.stack.currentIndex() == 4
    assert window.artwork.tabs.currentIndex() == 1
    assert window.artwork.scene_prompt.toPlainText() == "The old forest path."
    window.artwork.scene_selector.setCurrentIndex(1)
    assert window.artwork.scene_prompt.toPlainText() == "A bird in a tree."
    window.director.plan["scenes"] = [second, first]
    window.artwork.refresh_scenes()
    assert window.artwork.scene_prompt.toPlainText() == "The old forest path."
    window.artwork.scene_selector.setCurrentIndex(0)
    assert window.artwork.scene_prompt.toPlainText() == "A bird in a tree."
    window.close()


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
