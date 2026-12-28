"""Editable art direction and reusable character descriptions."""
from uuid import uuid4

from PySide6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QPlainTextEdit, QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

from .artwork import STYLES, compose_prompt, default_artwork, scene_key


class ArtworkStudio(QWidget):
    def __init__(self, studio):
        super().__init__()
        self.studio = studio
        self.plan = default_artwork()
        self.loading = False

        layout = QVBoxLayout(self)
        style_form = QFormLayout()
        self.style = QComboBox()
        self.style.setEditable(True)
        self.style.addItems(STYLES)
        self.style.currentTextChanged.connect(self.update_style)
        self.style_notes = QPlainTextEdit()
        self.style_notes.setMaximumHeight(90)
        self.style_notes.textChanged.connect(self.update_style_notes)
        style_form.addRow("Visual style", self.style)
        style_form.addRow("Additional style guidance", self.style_notes)
        layout.addLayout(style_form)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._characters_page(), "Characters")
        self.tabs.addTab(self._scenes_page(), "Scenes")
        layout.addWidget(self.tabs, 1)

        self.status = QLabel(
            "Local image generation is not configured. Choose and approve a model before "
            "downloading it; no images are generated or sent online here."
        )
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.restore({})

    def _characters_page(self):
        page = QWidget()
        layout = QHBoxLayout(page)
        self.characters = QListWidget()
        self.characters.currentRowChanged.connect(self.show_character)
        layout.addWidget(self.characters, 1)

        details = QWidget()
        form = QFormLayout(details)
        self.character_name = QLineEdit()
        self.character_name.textChanged.connect(self.edit_character)
        self.character_appearance = QPlainTextEdit()
        self.character_appearance.setPlaceholderText(
            "Describe stable visual traits such as age, colors, clothing and distinguishing features."
        )
        self.character_appearance.textChanged.connect(self.edit_character)
        form.addRow("Name", self.character_name)
        form.addRow("Appearance reference", self.character_appearance)
        controls = QHBoxLayout()
        add = QPushButton("Add character")
        add.clicked.connect(self.add_character)
        sync = QPushButton("Add storyboard characters")
        sync.clicked.connect(self.sync_characters)
        remove = QPushButton("Remove")
        remove.clicked.connect(self.remove_character)
        controls.addWidget(add)
        controls.addWidget(sync)
        controls.addWidget(remove)
        form.addRow(controls)
        layout.addWidget(details, 2)
        return page

    def _scenes_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.scene_selector = QComboBox()
        self.scene_selector.currentIndexChanged.connect(self.show_scene)
        self.scene_prompt = QPlainTextEdit()
        self.scene_prompt.setPlaceholderText("Select a storyboard scene or write an art prompt.")
        self.scene_prompt.textChanged.connect(self.edit_scene)
        self.composed = QPlainTextEdit()
        self.composed.setReadOnly(True)
        self.composed.setPlaceholderText("Compose a prompt to include style and character references.")
        actions = QHBoxLayout()
        compose = QPushButton("Compose consistent prompt")
        compose.clicked.connect(self.compose_current)
        copy = QPushButton("Copy prompt")
        copy.clicked.connect(lambda: QApplication.clipboard().setText(
            self.composed.toPlainText()))
        actions.addWidget(compose)
        actions.addWidget(copy)
        layout.addWidget(QLabel("Scene visual direction"))
        layout.addWidget(self.scene_selector)
        layout.addWidget(self.scene_prompt, 1)
        layout.addLayout(actions)
        layout.addWidget(QLabel("Combined prompt"))
        layout.addWidget(self.composed, 1)
        return page

    def restore(self, plan):
        self.loading = True
        value = plan if isinstance(plan, dict) else {}
        self.plan = {
            "style": value.get("style", STYLES[0]),
            "style_notes": value.get("style_notes", ""),
            "characters": value.get("characters", []),
            "scene_prompts": value.get("scene_prompts", {})
            if isinstance(value.get("scene_prompts", {}), dict) else {},
        }
        self.style.setCurrentText(self.plan["style"])
        self.style_notes.setPlainText(self.plan["style_notes"])
        self.characters.clear()
        for character in self.plan["characters"]:
            self.characters.addItem(character.get("name", ""))
        self.scene_prompt.clear()
        self.composed.clear()
        self.loading = False
        self.refresh_scenes()
        self.show_character(self.characters.currentRow())

    def refresh_scenes(self):
        selected = self.scene_selector.currentIndex()
        scenes = self.studio.director.plan.get("scenes", [])
        self.scene_selector.blockSignals(True)
        self.scene_selector.clear()
        for index in range(len(scenes)):
            self.scene_selector.addItem(f"Scene {index + 1}")
        if scenes:
            self.scene_selector.setCurrentIndex(min(max(selected, 0), len(scenes) - 1))
        self.scene_selector.blockSignals(False)
        self.show_scene(self.scene_selector.currentIndex())

    def show_character(self, index):
        self.loading = True
        valid = 0 <= index < len(self.plan["characters"])
        self.character_name.setEnabled(valid)
        self.character_appearance.setEnabled(valid)
        if valid:
            character = self.plan["characters"][index]
            self.character_name.setText(character.get("name", ""))
            self.character_appearance.setPlainText(character.get("appearance", ""))
        else:
            self.character_name.clear()
            self.character_appearance.clear()
        self.loading = False

    def edit_character(self):
        if self.loading:
            return
        index = self.characters.currentRow()
        if 0 <= index < len(self.plan["characters"]):
            character = self.plan["characters"][index]
            character["name"] = self.character_name.text()
            character["appearance"] = self.character_appearance.toPlainText()
            self.characters.item(index).setText(character["name"] or "Unnamed character")
            self.changed()

    def add_character(self):
        character = {"id": uuid4().hex, "name": "", "appearance": ""}
        self.plan["characters"].append(character)
        self.characters.addItem("New character")
        self.characters.setCurrentRow(len(self.plan["characters"]) - 1)
        self.character_name.setFocus()
        self.changed()

    def sync_characters(self):
        names = [name.strip() for name in
                 self.studio.director.plan.get("characters", "").split(",") if name.strip()]
        existing = {item.get("name", "").strip().casefold()
                    for item in self.plan["characters"]}
        added = False
        for name in names:
            if name.casefold() not in existing:
                self.plan["characters"].append(
                    {"id": uuid4().hex, "name": name, "appearance": ""})
                self.characters.addItem(name)
                existing.add(name.casefold())
                added = True
        if added:
            self.changed()

    def remove_character(self):
        index = self.characters.currentRow()
        if 0 <= index < len(self.plan["characters"]):
            self.plan["characters"].pop(index)
            self.characters.takeItem(index)
            self.show_character(self.characters.currentRow())
            self.changed()

    def update_style(self, value):
        if not self.loading:
            self.plan["style"] = value
            self.changed()

    def update_style_notes(self):
        if not self.loading:
            self.plan["style_notes"] = self.style_notes.toPlainText()
            self.changed()

    def show_scene(self, index):
        scenes = self.studio.director.plan.get("scenes", [])
        valid = 0 <= index < len(scenes)
        self.scene_prompt.setEnabled(valid)
        self.composed.clear()
        self.loading = True
        if valid:
            scene = scenes[index]
            key = scene_key(scene)
            overrides = self.plan["scene_prompts"]
            self.scene_prompt.setPlainText(overrides.get(key, scene.get("prompt", "")))
        else:
            self.scene_prompt.clear()
        self.loading = False

    def edit_scene(self):
        if self.loading:
            return
        index = self.scene_selector.currentIndex()
        scenes = self.studio.director.plan.get("scenes", [])
        if 0 <= index < len(scenes):
            self.plan["scene_prompts"][scene_key(scenes[index])] = self.scene_prompt.toPlainText()
            self.changed()

    def compose_current(self):
        index = self.scene_selector.currentIndex()
        scenes = self.studio.director.plan.get("scenes", [])
        if index < 0:
            return
        scene = dict(scenes[index], prompt=self.scene_prompt.toPlainText())
        self.composed.setPlainText(compose_prompt(self.plan, scene))

    def changed(self):
        if not self.loading:
            self.studio.changed()
