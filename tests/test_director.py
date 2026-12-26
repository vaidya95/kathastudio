import os
import time
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QDialog, QTabWidget, QPlainTextEdit
from katha.database import Database
from katha.director import Brief, Extractive, validate, timing
from katha.projects import Library, Project
from katha.providers import Local, Cloud, cached, job_key, run_job
from katha.ui import Studio

STORIES = [
    ("English", 'Mira found a lost rabbit in the forest. Mira said, “Follow me!” She led it home.'),
    ("Marathi", 'एका गावात एक ससा होता। ससा म्हणाला, “चला!” ससा घरी गेला।'),
    ("Hindi", 'एक गाँव में एक खरगोश था। खरगोश बोला, “चलो!” वह घर गया।'),
]


@pytest.mark.parametrize("language,story", STORIES)
def test_offline(language, story):
    brief = Brief(story, language, 60, 120, "vertical")
    plan = Extractive().generate(brief)
    assert plan["characters"] and plan["locations"]
    assert any(scene["dialogue"] for scene in plan["scenes"])
    assert all(timing(scene, 120)[1] > 0 for scene in plan["scenes"])


def test_invalid_response():
    with pytest.raises(ValueError):
        validate({"scenes": []})


def test_unconfirmed_cloud(tmp_path, monkeypatch):
    monkeypatch.setenv("KATHA_AI_HOST", "example.invalid")
    monkeypatch.setenv("KATHA_AI_MODEL", "test")
    monkeypatch.setenv("KATHA_AI_INPUT_USD", "1")
    monkeypatch.setenv("KATHA_AI_OUTPUT_USD", "2")
    provider = Cloud()
    brief = Brief(STORIES[0][1], "English", 60, 120, "wide")
    assert provider.estimate(brief) > 0
    db = Database(tmp_path / "studio.db")
    def fail(brief):
        raise TimeoutError()
    monkeypatch.setattr(provider, "generate", fail)
    with pytest.raises(TimeoutError):
        run_job(db, provider, brief)
    assert cached(db, job_key(provider, brief)) is False


def test_director_window(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    library = Library(Database(tmp_path / "studio.db"))
    window = Studio(library)
    window.activate(Project("Book", *STORIES[0]))
    window.nav.setCurrentRow(9)
    director = window.director
    director.provider.setCurrentIndex(1)
    director.start()
    deadline = time.monotonic() + 10
    while window.job and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.01)
    assert not window.job and window.dirty
    assert cached(library.database, job_key(Extractive(), director.brief()))
    director.fields["title"].setPlainText("Mira")
    director.selector.setCurrentIndex(1)
    director.fields["narration"].setPlainText("Edited")
    director.move(1)
    director.approve()
    project = library.load(window.project.id)
    assert project.director["approved"]
    assert project.director["scenes"][1]["narration"] == "Edited"
    window.activate(project)
    def review(dialog):
        tabs = dialog.findChild(QTabWidget)
        tabs.widget(0).findChildren(QPlainTextEdit)[0].setPlainText("Corrected")
        return 1
    monkeypatch.setattr(QDialog, "exec", review)
    director.compare()
    assert director.plan["scenes"][0]["narration"] == "Corrected"
    assert not director.plan["approved"]
    director.approve()
    window.planner.rate.setValue(140)
    assert not director.plan["approved"]
    window.save()
    window.close()


def test_cloud_cancel_sends_nothing(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    window = Studio(Library(Database(tmp_path / "studio.db")))
    window.activate(Project("Book", *STORIES[0]))
    for key, value in dict(HOST="example.invalid", MODEL="demo", INPUT_USD="2", OUTPUT_USD="3").items():
        monkeypatch.setenv("KATHA_AI_" + key, value)
    confirmations = []
    monkeypatch.setattr("katha.director_ui.confirm", lambda parent, text: confirmations.append(text))
    window.director.provider.setCurrentIndex(2)
    window.director.start()
    assert window.job is None and "USD" in confirmations[0]
    assert "example.invalid" in confirmations[0]
    window.close()


@pytest.mark.skipif(os.getenv("KATHA_TEST_MODEL") != "1", reason="opt-in CPU inference")
@pytest.mark.parametrize("language,story", STORIES)
def test_real_model(language, story):
    plan = Local().generate(Brief(story, language, 30, 120, "vertical"))
    print(language, plan["title"], len(plan["scenes"]), plan["scenes"][0]["narration"])
    assert len(plan["scenes"]) >= 2
    if language != "English":
        assert plan["scenes"][0]["narration"] in story
        assert "mood." in plan["scenes"][0]["prompt"]
        assert any(s["dialogue"] in ("चला!", "चलो!") for s in plan["scenes"])
