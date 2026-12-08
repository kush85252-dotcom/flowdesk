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
        subtitle = QLabel("Configure how Flowdesk behaves on this device.")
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
        self._add_workspace_page()
        self._add_about_page()
        self.categories.setCurrentRow(0)
        self.categories.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.settings.settings_changed.connect(self._settings_changed)

    def _page(self, name, description):
        page = QWidget()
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
            "Advanced Mode reveals additional tools in supported Studios."
        )
        note.setObjectName("SettingsHint")
        note.setWordWrap(True)
        layout.addWidget(note)

        layout.addSpacing(10)
        layout.addWidget(self._field_label("Default opening Studio"))
        self.default_studio = QComboBox()
        self.default_studio.addItem("Overview", "overview")
        self.default_studio.addItem("Flowchart Studio", "flowchart")
        self.default_studio.addItem("Mind Map Studio", "mindmap")
        self.default_studio.addItem("Notes Studio", "notes")
        self.default_studio.addItem("Research Studio", "research")
        current = self.settings.get("general.default_studio", "overview")
        self.default_studio.setCurrentIndex(max(0, self.default_studio.findData(current)))
        self.default_studio.currentIndexChanged.connect(
            lambda: self.settings.set("general.default_studio", self.default_studio.currentData())
        )
        layout.addWidget(self.default_studio)
        layout.addSpacing(6)

        self.restore_check = QCheckBox("Restore my last workspace when Flowdesk starts")
        self.restore_check.setChecked(self.settings.get("general.restore_last_session", True))
        self.restore_check.toggled.connect(
            lambda value: self.settings.set("general.restore_last_session", value)
        )
        layout.addWidget(self.restore_check)
        layout.addStretch(1)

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

        self.compact_navigation_check = QCheckBox("Use compact studio navigation")
        self.compact_navigation_check.setChecked(
            self.settings.get("workspace.compact_navigation", False)
        )
        self.compact_navigation_check.toggled.connect(
            lambda enabled: self.settings.set("workspace.compact_navigation", enabled)
        )
        layout.addWidget(self.compact_navigation_check)
        compact_hint = QLabel(
            "Reduces studio-name text size and navigation button height and padding "
            "to give the workspace more room."
        )
        compact_hint.setObjectName("SettingsHint")
        compact_hint.setWordWrap(True)
        layout.addWidget(compact_hint)

        reset = QPushButton("Reset all settings")
        reset.setObjectName("Secondary")
        reset.clicked.connect(self._reset_settings)
        layout.addWidget(reset, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)

    def _add_about_page(self):
        layout = self._page(
            "About",
            "Flowdesk · Think. Plan. Build."
        )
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
            index = self.default_studio.findData(
                self.settings.get("general.default_studio", "overview")
            )
            if index >= 0:
                self.default_studio.setCurrentIndex(index)
        if key in ("general.restore_last_session", "*"):
            self.restore_check.setChecked(
                self.settings.get("general.restore_last_session", True)
            )
        if key in ("workspace.compact_navigation", "*"):
            blocked = self.compact_navigation_check.blockSignals(True)
            self.compact_navigation_check.setChecked(
                self.settings.get("workspace.compact_navigation", False)
            )
            self.compact_navigation_check.blockSignals(blocked)

    def _reset_settings(self):
        answer = QMessageBox.question(
            self,
            "Reset settings",
            "Restore all Flowdesk settings to their defaults?",
            QMessageBox.StandardButton.Reset | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Reset:
            self.settings.reset()
            self.advanced_mode_changed.emit(False)
