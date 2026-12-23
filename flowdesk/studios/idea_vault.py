"""Idea Vault: a local-first home for ideas, collections, and mind maps."""
from __future__ import annotations

import json
import uuid

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QMessageBox,
    QPushButton, QSplitter, QStackedWidget, QTextEdit, QVBoxLayout, QWidget,
    QComboBox, QInputDialog, QScrollArea,
)
from flowdesk.studios.mindmap import MindMapStudio


def _label(text, name=None):
    label = QLabel(text)
    if name:
        label.setObjectName(name)
    return label


def _button(text, callback, primary=False):
    button = QPushButton(text)
    button.setObjectName("Primary" if primary else "Secondary")
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(callback)
    return button


class IdeaVaultStudio(QWidget):
    """Idea library UI backed by the existing resources table."""

    def __init__(self, database):
        super().__init__()
        self.db = database
        self.current_idea_id = None
        self.current_collection_id = None
        self._ideas = []

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        sidebar = QFrame()
        sidebar.setObjectName("Panel")
        sidebar.setFixedWidth(190)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(12, 14, 12, 14)
        nav.setSpacing(7)
        nav.addWidget(_label("IDEA VAULT", "PanelTitle"))
        nav.addWidget(_label("A home for unfinished thoughts.", "Muted"))
        nav.addSpacing(12)
        self.nav_buttons = []
        self.pages = QStackedWidget()
        for title, page in (
            ("Overview", self._build_overview()),
            ("All Ideas", self._build_ideas()),
            ("Collections", self._build_collections()),
            ("Mind Maps", self._build_mindmaps()),
            ("Archive", self._build_archive()),
        ):
            index = self.pages.addWidget(page)
            button = QPushButton(title)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            nav.addWidget(button)
            self.nav_buttons.append(button)
        nav.addStretch(1)
        nav.addWidget(_label("SAVED ON THIS DEVICE", "Tagline"))

        outer.addWidget(sidebar)
        outer.addWidget(self.pages, 1)
        self.navigate(0)
        self.refresh_all()

    def _page(self, title, subtitle):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(10)
        layout.addWidget(_label(title, "PageTitle"))
        detail = _label(subtitle, "Muted")
        detail.setWordWrap(True)
        layout.addWidget(detail)
        return page, layout

    def _build_overview(self):
        page, layout = self._page(
            "Your ideas, in motion.",
            "A visual board for everything you're exploring, building, or keeping for later.",
        )
        top = QHBoxLayout()
        self.overview_stats = _label("", "PanelTitle")
        top.addWidget(self.overview_stats)
        top.addStretch()
        top.addWidget(_button("＋  New idea", self.new_idea, True))
        top.addWidget(_button("Open library", lambda: self.navigate(1)))
        layout.addLayout(top)

        board_scroll = QScrollArea()
        board_scroll.setWidgetResizable(True)
        board_scroll.setFrameShape(QFrame.Shape.NoFrame)
        board_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        board = QWidget()
        self._status_lanes = {}
        lane_row = QHBoxLayout(board)
        lane_row.setContentsMargins(0, 2, 0, 8)
        lane_row.setSpacing(10)
        for status in ("Inbox", "Exploring", "In progress", "Ready", "On hold"):
            lane = QFrame()
            lane.setObjectName("Panel")
            lane.setMinimumWidth(190)
            lane.setMaximumWidth(270)
            lane_layout = QVBoxLayout(lane)
            lane_layout.setContentsMargins(10, 11, 10, 10)
            lane_layout.setSpacing(8)
            header = QHBoxLayout()
            title = _label(status.upper(), "Tagline")
            count = _label("0", "Muted")
            header.addWidget(title)
            header.addStretch()
            header.addWidget(count)
            lane_layout.addLayout(header)
            cards = QVBoxLayout()
            cards.setSpacing(8)
            lane_layout.addLayout(cards)
            lane_layout.addStretch(1)
            lane_row.addWidget(lane)
            self._status_lanes[status] = (cards, count)
        lane_row.addStretch(1)
        board_scroll.setWidget(board)
        layout.addWidget(board_scroll, 1)

        self.recent_list = QListWidget()
        self.recent_list.setVisible(False)
        self.recent_list.itemDoubleClicked.connect(self._open_recent)
        return page

    def _build_ideas(self):
        page, layout = self._page(
            "All Ideas",
            "A comfortable library on the left, with your selected idea ready to edit on the right.",
        )
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)
        left = QFrame()
        left.setObjectName("Panel")
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(_label("YOUR LIBRARY", "PanelTitle"))
        self.idea_search = QLineEdit()
        self.idea_search.setPlaceholderText("Search ideas…")
        self.idea_search.textChanged.connect(self.refresh_ideas)
        left_layout.addWidget(self.idea_search)
        self.idea_list = QListWidget()
        self.idea_list.currentRowChanged.connect(self.select_idea)
        left_layout.addWidget(self.idea_list, 1)
        left_actions = QHBoxLayout()
        left_actions.addWidget(_button("New idea", self.new_idea, True))
        left_actions.addWidget(_button("Archive", self.archive_idea))
        left_layout.addLayout(left_actions)

        editor = QFrame()
        editor.setObjectName("Panel")
        editor_layout = QVBoxLayout(editor)
        editor_layout.addWidget(_label("IDEA EDITOR", "PanelTitle"))
        self.idea_title = QLineEdit()
        self.idea_title.setObjectName("DocumentTitle")
        self.idea_title.setPlaceholderText("Give this idea a name…")
        editor_layout.addWidget(self.idea_title)
        self.idea_description = QTextEdit()
        self.idea_description.setPlaceholderText("What is the thought? Add context, questions, rough plans, or anything useful…")
        editor_layout.addWidget(self.idea_description, 1)
        meta = QHBoxLayout()
        self.idea_tags = QLineEdit()
        self.idea_tags.setPlaceholderText("Tags, separated by commas")
        self.idea_status = QComboBox()
        self.idea_status.addItems(["Inbox", "Exploring", "In progress", "Ready", "On hold"])
        meta.addWidget(self.idea_tags, 2)
        meta.addWidget(self.idea_status, 1)
        editor_layout.addLayout(meta)
        self.idea_collection = QComboBox()
        editor_layout.addWidget(self.idea_collection)
        footer = QHBoxLayout()
        self.editor_status = _label("Ideas stay local.", "Muted")
        footer.addWidget(self.editor_status)
        footer.addStretch()
        footer.addWidget(_button("Save idea", self.save_idea, True))
        footer.addWidget(_button("Delete", self.delete_idea))
        editor_layout.addLayout(footer)
        split.addWidget(left)
        split.addWidget(editor)
        split.setSizes([300, 650])
        layout.addWidget(split, 1)
        return page

    def _build_collections(self):
        page, layout = self._page(
            "Collections",
            "Group related thoughts without forcing every idea into a rigid workflow.",
        )
        row = QHBoxLayout()
        self.collection_list = QListWidget()
        self.collection_list.currentRowChanged.connect(self.select_collection)
        row.addWidget(self.collection_list, 1)
        detail = QFrame()
        detail.setObjectName("Panel")
        detail_layout = QVBoxLayout(detail)
        detail_layout.addWidget(_label("COLLECTION", "PanelTitle"))
        self.collection_title = QLineEdit()
        self.collection_title.setPlaceholderText("Collection name")
        detail_layout.addWidget(self.collection_title)
        self.collection_description = QTextEdit()
        self.collection_description.setPlaceholderText("What belongs in this collection?")
        detail_layout.addWidget(self.collection_description, 1)
        detail_layout.addWidget(_button("Save collection", self.save_collection, True))
        detail_layout.addWidget(_button("New collection", self.new_collection))
        row.addWidget(detail, 2)
        layout.addLayout(row, 1)
        return page

    def _build_mindmaps(self):
        # Keep the existing editor and expose its established tools inside the vault.
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        tools = QHBoxLayout()
        self.mindmaps = MindMapStudio(self.db)
        tools.addWidget(self.mindmaps.layout_combo)
        for title, callback in (
            ("Root", self.mindmaps.add_root),
            ("Child", self.mindmaps.add_child),
            ("Sibling", self.mindmaps.add_sibling),
            ("Link", self.mindmaps.link_selected),
            ("Delete", self.mindmaps.delete_selected),
            ("Collapse", self.mindmaps.collapse_selected),
            ("Expand all", self.mindmaps.expand_all),
            ("Undo", self.mindmaps.undo),
            ("Redo", self.mindmaps.redo),
            ("Fit", self.mindmaps.fit_all),
            ("Save", self.mindmaps.save_document),
            ("Export PNG", self.mindmaps.export_png),
        ):
            tools.addWidget(_button(title, callback))
        layout.addLayout(tools)
        layout.addWidget(self.mindmaps, 1)
        return page

    def set_advanced_mode(self, enabled):
        self.mindmaps.set_advanced_mode(enabled)

    def _build_archive(self):
        page, layout = self._page(
            "Archived ideas",
            "Keep old thoughts out of your active library without losing them.",
        )
        self.archive_list = QListWidget()
        self.archive_list.currentRowChanged.connect(self.select_archived)
        layout.addWidget(self.archive_list, 1)
        actions = QHBoxLayout()
        self.archive_status = _label("Archived ideas can be restored at any time.", "Muted")
        actions.addWidget(self.archive_status)
        actions.addStretch()
        actions.addWidget(_button("Restore", self.restore_archived, True))
        actions.addWidget(_button("Delete permanently", self.delete_archived))
        layout.addLayout(actions)
        self._archived = []
        self.current_archived_id = None
        return page

    def navigate(self, index):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        if index == 0:
            self.refresh_overview()
        elif index == 1:
            self.refresh_ideas()
        elif index == 2:
            self.refresh_collections()
        elif index == 4:
            self.refresh_archive()

    def _rows(self, kind):
        with self.db.connect() as connection:
            return connection.execute(
                "SELECT id, title, content, updated_at FROM resources "
                "WHERE resource_type=? ORDER BY updated_at DESC", (kind,)
            ).fetchall()

    def _decode(self, row):
        try:
            return json.loads(row["content"] or "{}")
        except (TypeError, ValueError):
            return {}

    def refresh_all(self):
        self.refresh_overview()
        self.refresh_ideas()
        self.refresh_collections()
        self.refresh_archive()

    def refresh_archive(self):
        if not hasattr(self, "archive_list"):
            return
        self._archived = [
            row for row in self._rows("idea")
            if self._decode(row).get("archived")
        ]
        self.archive_list.clear()
        for row in self._archived:
            self.archive_list.addItem(row["title"])
        self.current_archived_id = None
        self.archive_list.setCurrentRow(-1)

    def select_archived(self, index):
        self.current_archived_id = (
            self._archived[index]["id"] if 0 <= index < len(self._archived) else None
        )

    def _update_archived_flag(self, archived):
        if not self.current_archived_id:
            return
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT content FROM resources WHERE id=? AND resource_type='idea'",
                (self.current_archived_id,),
            ).fetchone()
            if not row:
                return
            try:
                data = json.loads(row["content"] or "{}")
            except (TypeError, ValueError):
                data = {}
            data["archived"] = archived
            connection.execute(
                "UPDATE resources SET content=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (json.dumps(data, ensure_ascii=False), self.current_archived_id),
            )
        self.current_archived_id = None
        self.refresh_all()

    def restore_archived(self):
        self._update_archived_flag(False)

    def delete_archived(self):
        if not self.current_archived_id:
            return
        answer = QMessageBox.question(
            self, "Delete permanently", "This will permanently delete the archived idea. Continue?"
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        with self.db.connect() as connection:
            connection.execute(
                "DELETE FROM resources WHERE id=? AND resource_type='idea'",
                (self.current_archived_id,),
            )
        self.current_archived_id = None
        self.refresh_all()

    def refresh_overview(self):
        ideas = [r for r in self._rows("idea") if not self._decode(r).get("archived")]
        collections = self._rows("idea-collection")
        self.overview_stats.setText(
            f"{len(ideas)} ideas     ·     {len(collections)} collections"
        )
        if not hasattr(self, "_status_lanes"):
            return
        for cards, count in self._status_lanes.values():
            while cards.count():
                item = cards.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
        grouped = {status: [] for status in self._status_lanes}
        for row in ideas:
            status = self._decode(row).get("status", "Inbox")
            grouped.setdefault(status if status in grouped else "Inbox", []).append(row)
        for status, (cards, count) in self._status_lanes.items():
            rows = grouped.get(status, [])
            count.setText(str(len(rows)))
            for row in rows:
                data = self._decode(row)
                description = data.get("description", "").strip().replace("\\n", " ")
                preview = description[:88] + ("…" if len(description) > 88 else "")
                tags = "  ·  ".join(data.get("tags", [])[:2])
                label = row["title"] or "Untitled idea"
                if preview:
                    label += "\\n" + preview
                if tags:
                    label += "\\n#" + tags.replace("  ·  ", "  #")
                card = QPushButton(label)
                card.setCursor(Qt.CursorShape.PointingHandCursor)
                card.setStyleSheet(
                    "QPushButton { text-align:left; white-space:normal; "
                    "background:#17283d; color:#dce8f8; border:1px solid #2b405c; "
                    "border-radius:9px; padding:11px; font-size:10px; }"
                    "QPushButton:hover { background:#203b5b; border-color:#6095d2; }"
                )
                card.clicked.connect(
                    lambda checked=False, idea_id=row["id"]: self._open_idea_by_id(idea_id)
                )
                cards.addWidget(card)
            if not rows:
                empty = _label("Nothing here yet", "Muted")
                cards.addWidget(empty)

    def _open_idea_by_id(self, idea_id):
        self.navigate(1)
        for index, row in enumerate(self._ideas):
            if row["id"] == idea_id:
                self.idea_list.setCurrentRow(index)
                return

    def _open_recent(self, item):
        self.navigate(1)
        matches = self.idea_list.findItems(item.text(), Qt.MatchFlag.MatchExactly)
        if matches:
            self.idea_list.setCurrentItem(matches[0])

    def refresh_ideas(self, *_):
        if not hasattr(self, "idea_list"):
            return
        query = self.idea_search.text().strip().casefold()
        selected = self.current_idea_id
        self._ideas = [
            row for row in self._rows("idea")
            if not self._decode(row).get("archived")
            and (not query or query in (row["title"] + " " + row["content"]).casefold())
        ]
        self.idea_list.blockSignals(True)
        self.idea_list.clear()
        for row in self._ideas:
            data = self._decode(row)
            tags = ", ".join(data.get("tags", []))
            self.idea_list.addItem(row["title"] + (f"   ·   {tags}" if tags else ""))
        target = next((i for i, row in enumerate(self._ideas) if row["id"] == selected), -1)
        self.idea_list.setCurrentRow(target)
        self.idea_list.blockSignals(False)
        if target >= 0:
            self.select_idea(target)
        elif not self._ideas:
            self.current_idea_id = None
            self.idea_title.clear()
            self.idea_description.clear()
            self.idea_tags.clear()

    def select_idea(self, index):
        if not 0 <= index < len(self._ideas):
            return
        row = self._ideas[index]
        data = self._decode(row)
        self.current_idea_id = row["id"]
        self.idea_title.setText(row["title"])
        self.idea_description.setPlainText(data.get("description", ""))
        self.idea_tags.setText(", ".join(data.get("tags", [])))
        self.idea_status.setCurrentText(data.get("status", "Inbox"))
        self._refresh_collection_combo(data.get("collection_id"))
        self.editor_status.setText("Last updated: " + (row["updated_at"] or "just now"))

    def _refresh_collection_combo(self, selected=None):
        self.idea_collection.blockSignals(True)
        self.idea_collection.clear()
        self.idea_collection.addItem("No collection", "")
        for row in self._rows("idea-collection"):
            self.idea_collection.addItem(row["title"], row["id"])
        index = self.idea_collection.findData(selected or "")
        self.idea_collection.setCurrentIndex(max(0, index))
        self.idea_collection.blockSignals(False)

    def new_idea(self):
        self.navigate(1)
        self.current_idea_id = None
        self.idea_list.clearSelection()
        self.idea_title.clear()
        self.idea_description.clear()
        self.idea_tags.clear()
        self.idea_status.setCurrentText("Inbox")
        self._refresh_collection_combo()
        self.idea_title.setFocus()

    def save_idea(self):
        title = self.idea_title.text().strip()
        if not title:
            QMessageBox.information(self, "Give it a title", "Add a short title before saving this idea.")
            self.idea_title.setFocus()
            return
        idea_id = self.current_idea_id or str(uuid.uuid4())
        payload = {
            "description": self.idea_description.toPlainText(),
            "tags": [tag.strip() for tag in self.idea_tags.text().split(",") if tag.strip()],
            "status": self.idea_status.currentText(),
            "collection_id": self.idea_collection.currentData(),
            "archived": False,
        }
        with self.db.connect() as connection:
            connection.execute(
                "INSERT INTO resources(id,resource_type,title,content) VALUES(?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET title=excluded.title, content=excluded.content, "
                "updated_at=CURRENT_TIMESTAMP",
                (idea_id, "idea", title, json.dumps(payload, ensure_ascii=False)),
            )
        self.current_idea_id = idea_id
        self.editor_status.setText("Saved locally.")
        self.refresh_all()
        self.refresh_ideas()
        for i, row in enumerate(self._ideas):
            if row["id"] == idea_id:
                self.idea_list.setCurrentRow(i)
                break

    def archive_idea(self):
        if not self.current_idea_id:
            return
        with self.db.connect() as connection:
            row = connection.execute("SELECT content FROM resources WHERE id=?", (self.current_idea_id,)).fetchone()
            if not row:
                return
            try:
                data = json.loads(row["content"] or "{}")
            except ValueError:
                data = {}
            data["archived"] = True
            connection.execute("UPDATE resources SET content=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                               (json.dumps(data, ensure_ascii=False), self.current_idea_id))
        self.current_idea_id = None
        self.refresh_all()
        self.refresh_ideas()

    def delete_idea(self):
        if not self.current_idea_id:
            return
        answer = QMessageBox.question(self, "Delete idea", "Permanently delete this idea?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        with self.db.connect() as connection:
            connection.execute("DELETE FROM resources WHERE id=? AND resource_type='idea'", (self.current_idea_id,))
        self.current_idea_id = None
        self.refresh_all()
        self.refresh_ideas()

    def refresh_collections(self):
        if not hasattr(self, "collection_list"):
            return
        rows = self._rows("idea-collection")
        self._collections = rows
        self.collection_list.blockSignals(True)
        self.collection_list.clear()
        for row in rows:
            self.collection_list.addItem(row["title"])
        self.collection_list.blockSignals(False)
        if rows:
            self.collection_list.setCurrentRow(0)
        else:
            self.current_collection_id = None
            self.collection_title.clear()
            self.collection_description.clear()

    def select_collection(self, index):
        if not 0 <= index < len(self._collections):
            return
        row = self._collections[index]
        data = self._decode(row)
        self.current_collection_id = row["id"]
        self.collection_title.setText(row["title"])
        self.collection_description.setPlainText(data.get("description", ""))

    def new_collection(self):
        self.current_collection_id = None
        self.collection_list.clearSelection()
        self.collection_title.clear()
        self.collection_description.clear()
        self.collection_title.setFocus()

    def save_collection(self):
        title = self.collection_title.text().strip()
        if not title:
            QMessageBox.information(self, "Name your collection", "Enter a collection name first.")
            return
        collection_id = self.current_collection_id or str(uuid.uuid4())
        data = {"description": self.collection_description.toPlainText()}
        with self.db.connect() as connection:
            connection.execute(
                "INSERT INTO resources(id,resource_type,title,content) VALUES(?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET title=excluded.title, content=excluded.content, "
                "updated_at=CURRENT_TIMESTAMP",
                (collection_id, "idea-collection", title, json.dumps(data, ensure_ascii=False)),
            )
        self.current_collection_id = collection_id
        self.refresh_collections()
        self._refresh_collection_combo()
