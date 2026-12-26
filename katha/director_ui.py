"""Review and approval of a project storyboard."""
import logging
from PySide6.QtCore import QThread, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QPushButton, QLabel, QComboBox,
    QStackedWidget, QPlainTextEdit, QMessageBox, QInputDialog, QLineEdit, QDialog,
    QDialogButtonBox, QTabWidget,
)
from .director import Brief, Extractive, FIELDS, OVERVIEW, timing, validate
from .providers import Cloud, Local, MODEL, cached, job_key, run_job


class PlanJob(QThread):
    def __init__(self, database, brief, provider):
        super().__init__()
        self.database, self.brief, self.provider = database, brief, provider
        self.result = None
        self.error = ""

    def run(self):
        try:
            self.result = run_job(self.database, self.provider, self.brief)
        except Exception as exc:
            logging.warning("director_failed_%s", type(exc).__name__)
            self.error = ("No usable plan returned. Check provider billing before retrying."
                          if isinstance(self.provider, Cloud) else
                          f"Could not build the plan. {exc} Try a shorter story or offline extraction.")


def confirm(parent, text):
    b = QMessageBox.StandardButton
    return QMessageBox.question(parent, "Story Director", text, b.Yes | b.No, b.No) == b.Yes


class Director(QWidget):
    def __init__(self, studio):
        super().__init__()
        self.studio = studio
        self.fields = {}
        self.plan = {}
        self.loading = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        def strip(*widgets):
            bar = QHBoxLayout()
            for widget in widgets:
                bar.addWidget(widget)
            layout.addLayout(bar)

        def action(name, fn):
            button = QPushButton(name)
            button.clicked.connect(lambda: fn())
            return button

        self.provider = QComboBox()
        self.provider.addItems([Local.label, Extractive.label, "Cloud AI • requires approval"])
        if not MODEL.exists():
            self.provider.setCurrentIndex(1)
        build = action("Create plan", self.start)
        build.setObjectName("primary")
        strip(self.provider, build, action("Use title on YouTube", self.use_title))
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.selector = QComboBox()
        self.selector.currentIndexChanged.connect(self.show_part)
        strip(self.selector, action("+ Scene", self.add), action("Earlier", lambda: self.move(-1)),
              action("Later", lambda: self.move(1)), action("Remove", self.remove))
        self.stack = QStackedWidget()
        for keys in (OVERVIEW, FIELDS):
            box = QWidget()
            form = QFormLayout(box)
            form.setContentsMargins(0, 0, 0, 0)
            for key in keys:
                field = QPlainTextEdit()
                field.setStyleSheet("QPlainTextEdit { padding:5px; font-size:11pt; }")
                field.setTabChangesFocus(True)
                field.textChanged.connect(self.edit)
                self.fields[key] = field
                form.addRow("Visual prompt" if key == "prompt" else key.title(), field)
            self.stack.addWidget(box)
        layout.addWidget(self.stack, 1)
        self.info = QLabel()
        self.info.setWordWrap(True)
        strip(self.info, action("Compare source", self.compare), action("Approve and save", self.approve))
        self.restore({})
        self.provider.currentIndexChanged.connect(self.refresh)

    def brief(self):
        s = self.studio
        p = s.planner.draft()
        return Brief(s.editor.toPlainText().strip(), s.language.currentText(),
                     p["seconds"], p["rate"], p["format"])

    def restore(self, plan):
        self.plan = plan or {**dict.fromkeys(OVERVIEW, ""), "scenes": []}
        self.rebuild(0)

    def rebuild(self, index):
        self.selector.blockSignals(True)
        self.selector.clear()
        self.selector.addItem("Overview")
        for i in range(len(self.plan["scenes"])):
            self.selector.addItem(f"Scene {i+1}")
        self.selector.setCurrentIndex(index)
        self.selector.blockSignals(False)
        self.show_part(index)

    def show_part(self, index):
        if index < 0:
            return
        self.loading = True
        self.stack.setCurrentIndex(int(index > 0))
        source = self.plan["scenes"][index-1] if index else self.plan
        for key in FIELDS if index else OVERVIEW:
            self.fields[key].setPlainText(source[key])
        self.loading = False
        self.refresh()

    def edit(self):
        if self.loading:
            return
        i = self.selector.currentIndex()
        source = self.plan["scenes"][i-1] if i else self.plan
        for key in FIELDS if i else OVERVIEW:
            source[key] = self.fields[key].toPlainText()
        self.modified()

    def modified(self):
        self.plan.setdefault("source", self.brief().key)
        self.plan["approved"] = False
        self.studio.changed()
        self.refresh()

    def refresh(self):
        brief = self.brief()
        scenes = self.plan["scenes"]
        stats = [timing(s, brief.rate) for s in scenes]
        words = sum(w for w, _ in stats)
        seconds = sum(t for _, t in stats)
        state = "Approved" if self.plan.get("approved") else "Draft"
        if self.plan.get("source", brief.key) != brief.key:
            state = "Story or targets changed • review again"
        self.status.setText(f"{state}   ·   {self.plan.get('provider', 'Manual')}   ·   "
                            f"{len(scenes)} scenes   ·   {words}/{brief.budget} words   ·   "
                            f"~{seconds}s / {brief.seconds}s")
        for n, (w, t) in enumerate(stats, 1):
            self.selector.setItemText(n, f"Scene {n}   ·   {w} words   ·   ~{t}s")
        hint = "Check the story, names and spoken lines before approval."
        if self.provider.currentIndex() == 0 and brief.language in ("Marathi", "Hindi"):
            hint = "Local mode selects source lines and uses AI for shot direction."
        self.info.setText(f"Trim about {words-brief.budget} words to fit." if words > brief.budget
                          else hint)

    def add(self):
        if len(self.plan["scenes"]) >= 100:
            return
        i = self.selector.currentIndex()
        self.plan["scenes"].insert(i, dict.fromkeys(FIELDS, ""))
        self.rebuild(i+1)
        self.modified()

    def move(self, delta):
        i = self.selector.currentIndex()-1
        scenes = self.plan["scenes"]
        if i >= 0 and 0 <= i+delta < len(scenes):
            scenes.insert(i+delta, scenes.pop(i))
            self.rebuild(i+delta+1)
            self.modified()

    def remove(self):
        i = self.selector.currentIndex()
        if i and confirm(self, f"Remove scene {i} from this draft?"):
            self.plan["scenes"].pop(i-1)
            self.rebuild(i-1)
            self.modified()

    def use_title(self):
        title = self.plan["title"].strip()
        if title and confirm(self, "Replace the YouTube Planner title with this title?"):
            self.studio.planner.title.setText(title.replace("\n", " "))
            self.studio.nav.setCurrentRow(8)

    def compare(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Check each scene against your original story")
        dialog.resize(920, 560)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Original story on the left   •   Copy exact lines into the script on the right."))
        split = QHBoxLayout()
        original = QPlainTextEdit(self.studio.editor.toPlainText())
        original.setReadOnly(True)
        split.addWidget(original)
        tabs = QTabWidget()
        edits = []
        for index, scene in enumerate(self.plan["scenes"], 1):
            page = QWidget()
            form = QVBoxLayout(page)
            edits.append({})
            for field in ("narration", "dialogue"):
                form.addWidget(QLabel(field.title()))
                box = QPlainTextEdit(scene[field])
                edits[-1][field] = box
                form.addWidget(box)
            tabs.addTab(page, f"Scene {index}")
        if not edits:
            QMessageBox.information(self, "Review", "Create or add a scene first.")
            dialog.deleteLater()
            return
        tabs.setCurrentIndex(max(0, self.selector.currentIndex()-1))
        split.addWidget(tabs)
        layout.addLayout(split)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec():
            changed = False
            for scene, fields in zip(self.plan["scenes"], edits):
                for key, box in fields.items():
                    if scene[key] != box.toPlainText():
                        scene[key] = box.toPlainText()
                        changed = True
            self.show_part(self.selector.currentIndex())
            if changed:
                self.modified()
        dialog.deleteLater()

    def approve(self):
        brief = self.brief()
        try:
            validate(self.plan)
        except ValueError as exc:
            QMessageBox.warning(self, "Review plan", str(exc))
            return
        if self.plan.get("source") != brief.key and not confirm(
                self, "The story or targets changed. Approve these scenes for the current inputs?"):
            return
        if sum(timing(s, brief.rate)[0] for s in self.plan["scenes"]) > brief.budget:
            if not confirm(self, "The script exceeds the spoken word budget. Approve anyway?"):
                return
        self.plan.update(approved=True, source=brief.key)
        if not self.studio.save():
            self.plan["approved"] = False
            self.studio.changed()
        self.refresh()

    def start(self):
        brief = self.brief()
        if not brief.story:
            QMessageBox.information(self, "Story required", "Add text in Story Editor first.")
            return
        if (self.plan["scenes"] or any(self.plan[k] for k in OVERVIEW)) and not confirm(
                self, "Replace this storyboard if a plan is available? Your source story stays intact."):
            return
        try:
            provider = (Local, Extractive, Cloud)[self.provider.currentIndex()]()
            previous = cached(self.studio.library.database, job_key(provider, brief))
            if previous:
                self.accept_result(previous, provider.label, brief)
                self.studio.statusBar().showMessage("Reused completed plan", 4000)
                return
            if isinstance(provider, Cloud):
                amount = provider.estimate(brief)
                warning = ("An earlier request may already have been billed. Verify it before retrying.\n"
                           if previous is False else "")
                if not confirm(self, warning + f"Send the story and targets to {provider.label}?\n"
                               f"Estimated USD {amount:.6f} using your rates. Actual cost may differ. "
                               "Authorize one request?"):
                    return
                key, ok = QInputDialog.getText(self, "One request", f"API key for {provider.host}",
                                               QLineEdit.EchoMode.Password)
                if not ok or not key.strip():
                    return
                provider.key = key.strip()
            s = self.studio
            s.job = PlanJob(s.library.database, brief, provider)
            s.job.finished.connect(self.finished)
            s.centralWidget().setEnabled(False)
            s.progress.setRange(0, 0)
            s.progress.show()
            s.statusBar().showMessage("Planning scenes… CPU generation can take several minutes.")
            s.job.start()
        except Exception as exc:
            QMessageBox.warning(self, "Cannot start planning", str(exc))

    def finished(self):
        s = self.studio
        job, s.job = s.job, None
        s.centralWidget().setEnabled(True)
        s.progress.hide()
        s.statusBar().clearMessage()
        if job.error:
            QMessageBox.warning(self, "Story Director", job.error)
        else:
            self.accept_result(job.result, job.provider.label, job.brief)

    def accept_result(self, result, label, brief):
        if label == Local.label and brief.language in ("Marathi", "Hindi"):
            label = "Source lines + AI shots"
        self.restore(dict(result, provider=label, source=brief.key, approved=False))
        self.studio.changed()
        logging.info("story_plan_ready")
