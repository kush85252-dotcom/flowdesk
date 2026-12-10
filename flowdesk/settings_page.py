"""Settings interface backed by the persistent JSON settings manager."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QListWidget, QMessageBox, QPushButton, QScrollArea, QStackedWidget,
    QVBoxLayout, QWidget
)


class SettingsPage(QWidget):
    advanced_mode_changed = Signal(bool)

    def __init__(self, settings, database=None):
        super().__init__()
        self.settings = settings
        self.database = database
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
        self._add_plugins_page()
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


    def _add_plugins_page(self):
        layout = self._page(
            "Plugins",
            "Discover and manage extensions installed for this Flowdesk user."
        )

        from flowdesk.plugin_manager import PluginManager

        self.plugin_manager = PluginManager()

        toolbar = QHBoxLayout()
        self.plugin_count = QLabel("Scanning plugins…")
        self.plugin_count.setObjectName("Muted")
        locate = QPushButton("Locate Plugin")
        locate.setObjectName("Primary")
        locate.clicked.connect(self._locate_plugin)
        open_folder = QPushButton("Open Plugins Folder")
        open_folder.setObjectName("Secondary")
        open_folder.clicked.connect(self._open_plugins_folder)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(self._refresh_plugins)
        toolbar.addWidget(self.plugin_count)
        toolbar.addStretch(1)
        toolbar.addWidget(locate)
        toolbar.addWidget(open_folder)
        toolbar.addWidget(refresh)
        layout.addLayout(toolbar)

        builtins_title = QLabel("BUILT-IN PLUGINS")
        builtins_title.setObjectName("SettingsFieldLabel")
        layout.addWidget(builtins_title)
        builtins_hint = QLabel(
            "Ready-to-use Flowdesk utilities. These run locally and do not load third-party code."
        )
        builtins_hint.setObjectName("SettingsHint")
        builtins_hint.setWordWrap(True)
        layout.addWidget(builtins_hint)

        builtin_actions = QHBoxLayout()
        for title, description, action_text, callback in (
            ("Workspace Backup", "Create a consistent backup of the local database and settings.", "Back up", self._backup_workspace),
            ("Workspace Inspector", "See how many notes, ideas, and sources are stored locally.", "Inspect", self._inspect_workspace),
            ("Data Exporter", "Export saved workspace records and links to a JSON file.", "Export JSON", self._export_workspace),
        ):
            card = QFrame()
            card.setObjectName("Panel")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 10, 12, 10)
            card_layout.setSpacing(6)
            name = QLabel(title)
            name.setObjectName("SettingsTitle")
            detail = QLabel(description)
            detail.setObjectName("SettingsHint")
            detail.setWordWrap(True)
            action = QPushButton(action_text)
            action.setObjectName("Secondary")
            action.clicked.connect(callback)
            card_layout.addWidget(name)
            card_layout.addWidget(detail)
            card_layout.addWidget(action, 0, Qt.AlignmentFlag.AlignLeft)
            builtin_actions.addWidget(card, 1)
        layout.addLayout(builtin_actions)

        self.plugins_scroll = QScrollArea()
        self.plugins_scroll.setWidgetResizable(True)
        self.plugins_scroll.setFrameShape(QFrame.Shape.NoFrame)
        # QScrollArea paints its viewport separately from the scroll area itself.
        # Keep that viewport transparent so the dark Settings background shows
        # through instead of the platform's default white viewport.
        self.plugins_scroll.viewport().setStyleSheet("background: transparent; border: 0;")

        self.plugins_content = QWidget()
        self.plugins_content.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground, True
        )
        self.plugins_content.setStyleSheet("background: transparent;")
        self.plugins_layout = QVBoxLayout(self.plugins_content)
        self.plugins_layout.setContentsMargins(0, 4, 4, 4)
        self.plugins_layout.setSpacing(10)
        self.plugins_scroll.setWidget(self.plugins_content)
        layout.addWidget(self.plugins_scroll, 1)

        self._refresh_plugins()

    def _backup_workspace(self):
        if self.database is None:
            QMessageBox.warning(self, "Backup unavailable", "The workspace database is not connected.")
            return
        from flowdesk.builtin_plugins import BuiltinPluginService

        destination = QFileDialog.getExistingDirectory(
            self, "Choose backup destination", str(self.database.path.parent)
        )
        if not destination:
            return
        try:
            files = BuiltinPluginService(self.database, self.settings).create_backup(destination)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Backup failed", str(error))
            return
        QMessageBox.information(
            self, "Backup created",
            "Workspace backup created successfully:\n" + "\n".join(str(path) for path in files),
        )

    def _inspect_workspace(self):
        if self.database is None:
            QMessageBox.warning(self, "Inspection unavailable", "The workspace database is not connected.")
            return
        from flowdesk.builtin_plugins import BuiltinPluginService

        try:
            report = BuiltinPluginService(self.database, self.settings).inspect_workspace()
        except Exception as error:
            QMessageBox.warning(self, "Inspection failed", str(error))
            return
        lines = [f"{kind}: {count}" for kind, count in report["resource_counts"].items()]
        lines = lines or ["No saved resources yet."]
        lines.append(f"Links: {report['link_count']}")
        QMessageBox.information(self, "Workspace Inspector", "\n".join(lines))

    def _export_workspace(self):
        if self.database is None:
            QMessageBox.warning(self, "Export unavailable", "The workspace database is not connected.")
            return
        from flowdesk.builtin_plugins import BuiltinPluginService

        path, _ = QFileDialog.getSaveFileName(
            self, "Export workspace data", "flowdesk-data.json", "JSON files (*.json)"
        )
        if not path:
            return
        try:
            exported = BuiltinPluginService(self.database, self.settings).export_json(path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Export failed", str(error))
            return
        QMessageBox.information(self, "Export complete", f"Workspace data exported to:\n{exported}")

    def _refresh_plugins(self):
        while self.plugins_layout.count():
            item = self.plugins_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        plugins = self.plugin_manager.get_plugins()
        count = len(plugins)
        self.plugin_count.setText(
            f"{count} installed plugin{'s' if count != 1 else ''}"
        )

        if not plugins:
            empty = QFrame()
            empty.setObjectName("Panel")
            empty_layout = QVBoxLayout(empty)
            empty_layout.setContentsMargins(18, 18, 18, 18)
            title = QLabel("No plugins found")
            title.setObjectName("SettingsTitle")
            detail = QLabel(
                "Install a plugin in the Flowdesk plugins folder. "
                "Each plugin must include a valid plugin.json manifest."
            )
            detail.setObjectName("SettingsHint")
            detail.setWordWrap(True)
            empty_layout.addWidget(title)
            empty_layout.addWidget(detail)
            self.plugins_layout.addWidget(empty)
        else:
            for plugin in plugins:
                card = QFrame()
                card.setObjectName("Panel")
                card_layout = QVBoxLayout(card)
                card_layout.setContentsMargins(16, 14, 16, 14)
                card_layout.setSpacing(6)

                name = QLabel(plugin["name"])
                name.setObjectName("SettingsTitle")

                description = QLabel(plugin["description"])
                description.setObjectName("SettingsHint")
                description.setWordWrap(True)

                metadata = QLabel(
                    f"Installed  ·  Version {plugin['version']}  ·  {plugin['id']}"
                )

                card_layout.addWidget(name)
                card_layout.addWidget(description)
                card_layout.addWidget(metadata)
                self.plugins_layout.addWidget(card)

        self.plugins_layout.addStretch(1)


    def _locate_plugin(self):
        source = QFileDialog.getExistingDirectory(
            self, "Locate a Flowdesk plugin folder",
            str(self.plugin_manager.plugins_dir.parent),
        )
        if not source:
            return
        try:
            installed_path = self.plugin_manager.install_plugin_folder(source)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Plugin not added", str(error))
            return
        QMessageBox.information(
            self, "Plugin added",
            f"The plugin was added successfully to:\n{installed_path}",
        )
        self._refresh_plugins()

    def _open_plugins_folder(self):
        import os
        import subprocess
        import sys

        folder = self.plugin_manager.plugins_dir
        folder.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(str(folder))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except OSError as error:
            QMessageBox.warning(self, "Could not open folder", str(error))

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

        release = QLabel("VERSION 1.1  ·  IN DEVELOPMENT")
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
