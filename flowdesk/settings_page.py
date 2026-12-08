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

        reset = QPushButton("Reset all settings")
        reset.setObjectName("Secondary")
        reset.clicked.connect(self._reset_settings)
        layout.addWidget(reset, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)

    def _add_about_page(self):
        layout = self._page(
            "About",
            "A little more about your Flowdesk workspace."
        )

        intro = QFrame()
        intro.setObjectName("Panel")
        intro_layout = QVBoxLayout(intro)
        intro_layout.setContentsMargins(20, 18, 20, 18)
        intro_layout.setSpacing(7)

        name = QLabel("Flowdesk")
        name.setObjectName("HeroTitle")
        intro_layout.addWidget(name)

        tagline = QLabel("THINK. PLAN. BUILD.")
        tagline.setObjectName("Eyebrow")
        intro_layout.addWidget(tagline)

        summary = QLabel(
            "Flowdesk is a free, open-source desktop workspace for visual thinking, "
            "planning, note-taking, and research. Its tools live together in one "
            "local-first application."
        )
        summary.setObjectName("Muted")
        summary.setWordWrap(True)
        intro_layout.addWidget(summary)
        layout.addWidget(intro)

        details = QFrame()
        details.setObjectName("Panel")
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(18, 16, 18, 16)
        details_layout.setSpacing(9)

        details_title = QLabel("YOUR WORKSPACE")
        details_title.setObjectName("SettingsTitle")
        details_layout.addWidget(details_title)

        studios = QLabel(
            "<b>Flowchart Studio</b> · Build visual processes and diagrams.<br>"
            "<b>Mind Map Studio</b> · Explore ideas and relationships.<br>"
            "<b>Notes Studio</b> · Write and organize notes.<br>"
            "<b>Research Studio</b> · Browse and collect reference sources."
        )
        studios.setObjectName("SettingsHint")
        studios.setWordWrap(True)
        details_layout.addWidget(studios)

        privacy = QLabel(
            "Your workspace data and settings are designed to stay on this device. "
            "Research Studio can connect to websites you choose to visit."
        )
        privacy.setObjectName("SettingsHint")
        privacy.setWordWrap(True)
        details_layout.addWidget(privacy)
        layout.addWidget(details)

        info = QFrame()
        info.setObjectName("Panel")
        info_layout = QVBoxLayout(info)
        info_layout.setContentsMargins(18, 16, 18, 16)
        info_layout.setSpacing(7)

        release = QLabel("VERSION 0.3.0  ·  IN DEVELOPMENT")
        release.setObjectName("SettingsTitle")
        info_layout.addWidget(release)

        license_label = QLabel("License: MIT")
        license_label.setObjectName("SettingsHint")
        info_layout.addWidget(license_label)

        repository = QLabel(
            'Source code and updates: '
            '<a href="https://github.com/kush85252-dotcom/flowdesk">'
            'github.com/kush85252-dotcom/flowdesk</a>'
        )
        repository.setObjectName("SettingsHint")
        repository.setWordWrap(True)
        repository.setOpenExternalLinks(True)
        info_layout.addWidget(repository)
        layout.addWidget(info)

        settings_title = QLabel("SETTINGS FILE")
        settings_title.setObjectName("SettingsFieldLabel")
        layout.addWidget(settings_title)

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
