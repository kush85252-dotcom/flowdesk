"""Settings interface backed by the persistent JSON settings manager."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QListWidget,
    QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget
)


class SettingsPage(QWidget):
    advanced_mode_changed = Signal(bool)

    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.setObjectName("SettingsPage")
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 28)
        root.setSpacing(16)

        heading = QVBoxLayout()
        heading.setSpacing(5)
        title = QLabel("Settings")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Make Flowdesk work the way you prefer.")
        subtitle.setObjectName("Muted")
        heading.addWidget(title)
        heading.addWidget(subtitle)
        root.addLayout(heading)

        body = QHBoxLayout()
        body.setSpacing(14)
        self.categories = QListWidget()
        self.categories.setObjectName("SettingsCategories")
        self.categories.setFixedWidth(190)
        self.stack = QStackedWidget()
        body.addWidget(self.categories)
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)

        self._add_general_page()
        self._add_appearance_page()
        self._add_workspace_page()
        self._add_about_page()
        self.categories.setCurrentRow(0)
        self.categories.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.settings.settings_changed.connect(self._settings_changed)

    def _page(self, name, description):
        page = QWidget()
        page.setObjectName("SettingsCategoryPage")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)
        title = QLabel(name)
        title.setObjectName("SettingsTitle")
        detail = QLabel(description)
        detail.setObjectName("Muted")
        detail.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(detail)
        self.categories.addItem(name)
        self.stack.addWidget(page)
        return layout

    def _add_general_page(self):
        layout = self._page(
            "General",
            "Choose how Flowdesk starts and which feature level is active."
        )
        self.mode_check = QCheckBox("Enable Advanced Mode")
        self.mode_check.setObjectName("SettingsCheck")
        self.mode_check.setChecked(self.settings.get("mode") == "advanced")
        self.mode_check.toggled.connect(self._set_advanced_mode)
        layout.addWidget(self.mode_check)
        note = QLabel(
            "Advanced Mode reveals dedicated advanced tool panels in Flowchart, "
            "Mind Map, Notes, and Pseudocode Studios."
        )
        note.setObjectName("SettingsHint")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addSpacing(10)
        layout.addWidget(self._field_label("Default opening Studio"))
        self.default_studio = QComboBox()
        for label, value in (
            ("Overview", "overview"), ("Flowchart Studio", "flowchart"),
            ("Mind Map Studio", "mindmap"), ("Notes Studio", "notes"),
            ("Pseudocode Studio", "pseudocode"),
        ):
            self.default_studio.addItem(label, value)
        current = self.settings.get("general.default_studio", "overview")
        self.default_studio.setCurrentIndex(max(0, self.default_studio.findData(current)))
        self.default_studio.currentIndexChanged.connect(
            lambda: self.settings.set("general.default_studio", self.default_studio.currentData())
        )
        layout.addWidget(self.default_studio)
        self.restore_check = QCheckBox("Restore my last workspace when Flowdesk starts")
        self.restore_check.setChecked(self.settings.get("general.restore_last_session", True))
        self.restore_check.toggled.connect(
            lambda value: self.settings.set("general.restore_last_session", value)
        )
        layout.addWidget(self.restore_check)
        layout.addStretch(1)

    def _add_appearance_page(self):
        layout = self._page(
            "Appearance",
            "Choose a comfortable look. These preferences apply to this device, not individual projects."
        )
        self.theme_combo = self._appearance_combo(
            layout, "Theme", "appearance.theme",
            (("Follow system", "system"), ("Dark", "dark"), ("Light", "light"))
        )
        self.accent_combo = self._appearance_combo(
            layout, "Accent color", "appearance.accent",
            (("Flowdesk Blue", "blue"), ("System accent", "system"))
        )
        self.materials_combo = self._appearance_combo(
            layout, "Window materials", "appearance.materials",
            (("Follow system", "system"), ("Enabled", "enabled"), ("Disabled", "disabled"))
        )
        self.motion_combo = self._appearance_combo(
            layout, "Motion", "appearance.motion",
            (("Follow system", "system"), ("Reduced motion", "reduced"))
        )
        self.density_combo = self._appearance_combo(
            layout, "Interface density", "appearance.density",
            (("Comfortable", "comfortable"), ("Compact", "compact"))
        )
        hint = QLabel(
            "Material effects depend on operating-system support. Editors and diagram canvases "
            "remain opaque to keep your work readable."
        )
        hint.setObjectName("SettingsHint")
        hint.setWordWrap(True)
        layout.addSpacing(8)
        layout.addWidget(hint)
        layout.addStretch(1)

    def _appearance_combo(self, layout, label, key, options):
        layout.addWidget(self._field_label(label))
        combo = QComboBox()
        for title, value in options:
            combo.addItem(title, value)
        current = self.settings.get(key)
        combo.setCurrentIndex(max(0, combo.findData(current)))
        combo.currentIndexChanged.connect(
            lambda _index, widget=combo, setting=key:
                self.settings.set(setting, widget.currentData())
        )
        layout.addWidget(combo)
        return combo

    def _add_workspace_page(self):
        layout = self._page(
            "Workspace",
            "Flowdesk remembers your window size and the last Studio you used."
        )
        info = QLabel(
            "Workspace preferences are stored separately from your notes, "
            "mind maps, flowcharts and other project data."
        )
        info.setObjectName("SettingsHint")
        info.setWordWrap(True)
        layout.addWidget(info)
        reset = QPushButton("Reset all settings")
        reset.setObjectName("Secondary")
        reset.clicked.connect(self._reset_settings)
        layout.addWidget(reset, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)

    def _add_about_page(self):
        layout = self._page("About", "Flowdesk · Think. Plan. Build.")
        version = QLabel("Version 0.3.0 · Early development")
        version.setObjectName("SettingsHint")
        layout.addWidget(version)
        local = QLabel("Your settings are stored locally as a readable JSON file.")
        local.setObjectName("SettingsHint")
        local.setWordWrap(True)
        layout.addWidget(local)
        location = QLabel(str(self.settings.path))
        location.setObjectName("SettingsPath")
        location.setWordWrap(True)
        layout.addWidget(location)
        layout.addStretch(1)

    def _field_label(self, text):
        label = QLabel(text)
        label.setObjectName("SettingsFieldLabel")
        return label

    def _set_advanced_mode(self, enabled):
        self.settings.set("mode", "advanced" if enabled else "standard")
        self.advanced_mode_changed.emit(enabled)

    def _settings_changed(self, key, value):
        if key in ("mode", "*"):
            blocked = self.mode_check.blockSignals(True)
            self.mode_check.setChecked(self.settings.get("mode") == "advanced")
            self.mode_check.blockSignals(blocked)
        if key in ("general.default_studio", "*"):
            index = self.default_studio.findData(self.settings.get("general.default_studio", "overview"))
            if index >= 0:
                self.default_studio.setCurrentIndex(index)
        if key in ("general.restore_last_session", "*"):
            self.restore_check.setChecked(self.settings.get("general.restore_last_session", True))
        appearance_widgets = {
            "appearance.theme": self.theme_combo,
            "appearance.accent": self.accent_combo,
            "appearance.materials": self.materials_combo,
            "appearance.motion": self.motion_combo,
            "appearance.density": self.density_combo,
        }
        for setting, widget in appearance_widgets.items():
            if key in (setting, "*"):
                blocked = widget.blockSignals(True)
                index = widget.findData(self.settings.get(setting))
                if index >= 0:
                    widget.setCurrentIndex(index)
                widget.blockSignals(blocked)

    def _reset_settings(self):
        answer = QMessageBox.question(
            self, "Reset settings",
            "Restore all Flowdesk settings to their defaults?",
            QMessageBox.StandardButton.Reset | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Reset:
            self.settings.reset()
            self.advanced_mode_changed.emit(False)
