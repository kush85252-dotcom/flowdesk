"""Functional local editors for Flowdesk."""
import json, re, uuid
from pathlib import Path
from PySide6.QtCore import Qt, QRegularExpression, QUrl, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextListFormat, QTextDocument
from flowdesk.studios.advanced_tools import create_advanced_panel
from flowdesk.studios.research_browser import ResearchBrowser
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QTextEdit,QPlainTextEdit,QToolBar,QMessageBox,QFileDialog,QTabWidget,QPushButton,QListWidget,QListWidgetItem,QSplitter,QFormLayout,QInputDialog)

def btn(text, slot, primary=False):
    b=QPushButton(text); b.setObjectName("Primary" if primary else "Secondary"); b.clicked.connect(slot); return b

class StoreEditor(QWidget):
    kind="resource"
    def __init__(self, db, title, hint):
        super().__init__(); self.db=db; self.resource_id=None
        root=QVBoxLayout(self); root.setContentsMargins(30,26,30,28); root.setSpacing(12)
        h=QLabel(title); h.setObjectName("PageTitle"); root.addWidget(h)
        self.page_heading = h
        d=QLabel(hint); d.setObjectName("Muted"); root.addWidget(d)
        self.page_hint = d
        self.title=QLineEdit()
        self.title.setObjectName("DocumentTitle")
        self.title.setPlaceholderText("Give this document a name…")
        self.title.setMinimumHeight(42)
        root.addWidget(self.title)
        self.root=root
        self.status=QLabel("Saved on this device")
        self.status.setObjectName("Muted")
    def set_advanced_mode(self, enabled):
        if hasattr(self, 'advanced_panel'):
            self.advanced_panel.setVisible(bool(enabled))

    def save_data(self, data):
        rid=self.resource_id or str(uuid.uuid4()); title=self.title.text().strip() or "Untitled"
        with self.db.connect() as c:
            c.execute("""INSERT INTO resources(id,resource_type,title,content) VALUES(?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET title=excluded.title,content=excluded.content,updated_at=CURRENT_TIMESTAMP""",(rid,self.kind,title,data))
        self.resource_id=rid; self.status.setText("Saved locally · "+title)
    def rows(self):
        with self.db.connect() as c: return c.execute("SELECT id,title,content FROM resources WHERE resource_type=? ORDER BY updated_at DESC",(self.kind,)).fetchall()
    def latest(self):
        rows=self.rows()
        if rows: self.resource_id=rows[0]["id"]; self.title.setText(rows[0]["title"]); return rows[0]["content"]
        return None

class ResourceLinksPanel(QWidget):
    """Shared cross-Studio backlinks for any resource-backed editor."""

    def __init__(self, db, resource_id):
        super().__init__()
        self.db = db
        self.resource_id = resource_id
        self.setObjectName("Panel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        header = QHBoxLayout()
        header.addWidget(QLabel("CONNECTED RESOURCES"))
        header.addStretch()
        header.addWidget(btn("＋ Link", self.link_resource))
        header.addWidget(btn("Unlink", self.unlink_selected))
        layout.addLayout(header)
        self.items = QListWidget()
        self.items.setMaximumHeight(88)
        layout.addWidget(self.items)
        self.refresh()

    def refresh(self):
        self.items.clear()
        rid = self.resource_id()
        if not rid:
            self.items.addItem("Save this item to connect it to other Studios.")
            return
        for row in self.db.get_resource_links(rid):
            studio = {
                "note": "Notes", "idea": "Idea Vault",
                "research-source": "Research", "flowchart": "Flowchart",
                "mindmap": "Mind Maps",
            }.get(row["resource_type"], row["resource_type"].replace("-", " ").title())
            item = QListWidgetItem(f'{row["title"]}   ·   {studio}')
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            item.setData(Qt.ItemDataRole.UserRole + 1, row["relationship"])
            self.items.addItem(item)
        if self.items.count() == 0:
            self.items.addItem("No connections yet. Link a resource from another Studio.")

    def link_resource(self):
        rid = self.resource_id()
        if not rid:
            QMessageBox.information(self, "Save first", "Save this item before linking it.")
            return
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT id, resource_type, title FROM resources WHERE id <> ? ORDER BY title COLLATE NOCASE",
                (rid,),
            ).fetchall()
        if not rows:
            QMessageBox.information(self, "No resources yet", "Create another item in a Studio first.")
            return
        labels = [
            f'{row["title"]}  ·  {row["resource_type"].replace("-", " ").title()}'
            for row in rows
        ]
        choice, accepted = QInputDialog.getItem(self, "Link a resource", "Connect to:", labels, 0, False)
        if not accepted:
            return
        target = rows[labels.index(choice)]["id"]
        self.db.link_resources(rid, target, "related")
        self.db.link_resources(target, rid, "related")
        self.refresh()

    def unlink_selected(self):
        item = self.items.currentItem()
        rid = self.resource_id()
        if not rid or item is None or not item.data(Qt.ItemDataRole.UserRole):
            return
        target = item.data(Qt.ItemDataRole.UserRole)
        relationship = item.data(Qt.ItemDataRole.UserRole + 1) or "related"
        self.db.unlink_resources(rid, target, relationship)
        self.db.unlink_resources(target, rid, relationship)
        self.refresh()


class NotesEditor(StoreEditor):
    """Library-first writing workspace with automatic local saving."""

    kind = "note"

    def __init__(self, db):
        super().__init__(
            db,
            "Notes Studio",
            "A quiet writing space for notes, plans, and connected thinking.",
        )
        self.root.setContentsMargins(18, 16, 18, 16)
        self.root.setSpacing(10)

        header = QHBoxLayout()
        self.root.removeWidget(self.page_heading)
        header.addWidget(self.page_heading)
        header.addStretch()
        self.word_count = QLabel("0 words")
        self.word_count.setObjectName("Muted")
        header.addWidget(self.word_count)
        self.root.insertLayout(0, header)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search your notes…")
        self.search.textChanged.connect(self.refresh_library)

        self.editor = QTextEdit()
        self.editor.setObjectName("RichTextEditor")
        self.editor.setAcceptRichText(True)
        self.editor.setPlaceholderText(
            "Start with a thought…\n\nWrite freely. Your changes are saved on this device."
        )

        library = QWidget()
        library.setObjectName("Panel")
        library_layout = QVBoxLayout(library)
        library_layout.setContentsMargins(12, 12, 12, 12)
        library_layout.setSpacing(9)
        library_layout.addWidget(QLabel("YOUR LIBRARY"))
        library_layout.addWidget(self.search)
        self.note_list = QListWidget()
        self.note_list.setObjectName("NoteLibrary")
        self.note_list.currentRowChanged.connect(self.open_note)
        library_layout.addWidget(self.note_list, 1)
        library_layout.addWidget(btn("＋  New note", self.new, True))

        writing = QWidget()
        writing_layout = QVBoxLayout(writing)
        writing_layout.setContentsMargins(16, 12, 16, 12)
        writing_layout.setSpacing(9)
        writing_layout.addWidget(self.title)
        toolbar = QHBoxLayout()
        for label, callback in (
            ("B", self.bold), ("I", self.italic), ("U", self.underline),
            ("H1", lambda: self.set_heading(1)),
            ("H2", lambda: self.set_heading(2)), ("• List", self.bullets),
        ):
            control = btn(label, callback)
            control.setFixedWidth(48 if label != "• List" else 66)
            toolbar.addWidget(control)
        toolbar.addStretch()
        self.mode_button = btn("Switch to Markdown", self.toggle_markdown)
        toolbar.addWidget(self.mode_button)
        self.mode_label = QLabel("RICH TEXT")
        self.mode_label.setObjectName("Tagline")
        toolbar.addWidget(self.mode_label)
        writing_layout.addLayout(toolbar)
        writing_layout.addWidget(self.editor, 1)
        writing_layout.addWidget(self.status)
        self.links_panel = ResourceLinksPanel(db, lambda: self.resource_id)
        writing_layout.addWidget(self.links_panel)

        workspace = QSplitter(Qt.Orientation.Horizontal)
        workspace.setChildrenCollapsible(False)
        workspace.addWidget(library)
        workspace.addWidget(writing)
        workspace.setSizes([250, 820])
        workspace.setStretchFactor(0, 0)
        workspace.setStretchFactor(1, 1)
        self.root.addWidget(workspace, 1)

        self.advanced_panel = create_advanced_panel("notes", self)
        self.root.addWidget(self.advanced_panel)

        self._loading_note = False
        self._markdown_mode = False
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setSingleShot(True)
        self._autosave_timer.setInterval(850)
        self._autosave_timer.timeout.connect(self.save)
        self.editor.textChanged.connect(self.schedule_save)
        self.title.textChanged.connect(self.schedule_save)
        self.editor.textChanged.connect(self.update_word_count)

        self.refresh_library()
        self.update_word_count()

    def refresh_library(self, _query=None, selected_id=None):
        query = self.search.text().strip().casefold()
        records = self.rows()
        self._visible_notes = [
            row for row in records
            if not query or query in (row["title"] + " " + row["content"]).casefold()
        ]
        self.note_list.blockSignals(True)
        self.note_list.clear()
        for row in self._visible_notes:
            self.note_list.addItem(row["title"] or "Untitled")
        target = next(
            (i for i, row in enumerate(self._visible_notes)
             if row["id"] == (selected_id or self.resource_id)),
            0 if self._visible_notes else -1,
        )
        self.note_list.setCurrentRow(target)
        self.note_list.blockSignals(False)
        if target >= 0:
            self.open_note(target)
        elif not self._visible_notes:
            self._loading_note = True
            self.resource_id = None
            self.title.clear()
            self.editor.clear()
            self._loading_note = False

    def open_note(self, index):
        if not 0 <= index < len(getattr(self, "_visible_notes", [])):
            return
        row = self._visible_notes[index]
        self._autosave_timer.stop()
        self._loading_note = True
        self.resource_id = row["id"]
        self.title.setText(row["title"])
        self._markdown_mode = False
        self.mode_label.setText("RICH TEXT")
        self.mode_button.setText("Switch to Markdown")
        self.editor.setHtml(row["content"])
        self.status.setText("Saved locally")
        self._loading_note = False
        self.links_panel.refresh()
        self.update_word_count()

    def schedule_save(self, *_):
        if self._loading_note:
            return
        self.status.setText("Unsaved changes…")
        self._autosave_timer.start()

    def toggle_markdown(self):
        if not self._markdown_mode:
            markdown = self.editor.document().toMarkdown()
            self._loading_note = True
            self.editor.setPlainText(markdown)
            self._markdown_mode = True
            self.mode_label.setText("MARKDOWN")
            self.mode_button.setText("Switch to rich text")
            for widget in self.findChildren(QPushButton):
                if widget.text() in ("B", "I", "U", "H1", "H2", "• List"):
                    widget.setEnabled(False)
            self._loading_note = False
        else:
            markdown = self.editor.toPlainText()
            self._loading_note = True
            self.editor.setMarkdown(markdown)
            self._markdown_mode = False
            self.mode_label.setText("RICH TEXT")
            self.mode_button.setText("Switch to Markdown")
            for widget in self.findChildren(QPushButton):
                if widget.text() in ("B", "I", "U", "H1", "H2", "• List"):
                    widget.setEnabled(True)
            self._loading_note = False
        self.schedule_save()
        self.update_word_count()

    def update_word_count(self):
        words = len(self.editor.toPlainText().split())
        self.word_count.setText(f"{words:,} words")

    def bold(self):
        fmt = self.editor.currentCharFormat()
        fmt.setFontWeight(
            QFont.Weight.Normal if fmt.fontWeight() == QFont.Weight.Bold
            else QFont.Weight.Bold
        )
        self.editor.mergeCurrentCharFormat(fmt)

    def italic(self):
        fmt = self.editor.currentCharFormat()
        fmt.setFontItalic(not fmt.fontItalic())
        self.editor.mergeCurrentCharFormat(fmt)

    def underline(self):
        fmt = self.editor.currentCharFormat()
        fmt.setFontUnderline(not fmt.fontUnderline())
        self.editor.mergeCurrentCharFormat(fmt)

    def set_heading(self, level):
        from PySide6.QtGui import QTextBlockFormat
        cursor = self.editor.textCursor()
        block = QTextBlockFormat()
        block.setHeadingLevel(level)
        cursor.setBlockFormat(block)

    def bullets(self):
        fmt = QTextListFormat()
        fmt.setStyle(QTextListFormat.Style.ListDisc)
        self.editor.textCursor().insertList(fmt)

    def new(self):
        self._autosave_timer.stop()
        self._loading_note = True
        self.resource_id = None
        self.title.clear()
        self.editor.clear()
        self._markdown_mode = False
        self.mode_label.setText("RICH TEXT")
        self.mode_button.setText("Switch to Markdown")
        self._loading_note = False
        self.status.setText("New note · changes save automatically")
        self.links_panel.refresh()
        self.title.setFocus()
        self.update_word_count()

    def save(self):
        self._autosave_timer.stop()
        if self._markdown_mode:
            markdown_document = QTextDocument()
            markdown_document.setMarkdown(self.editor.toPlainText())
            content = markdown_document.toHtml()
        else:
            content = self.editor.toHtml()
        self.save_data(content)
        self.refresh_library(selected_id=self.resource_id)
        self.links_panel.refresh()
        self.status.setText("All changes saved locally")

class ResearchEditor(StoreEditor):
    """Research library paired with a real embedded web browser."""

    kind = "research-source"

    def __init__(self, db):
        super().__init__(
            db,
            "Research Studio",
            "Browse the web inside Flowdesk, collect sources, and keep your findings together.",
        )
        self.root.setContentsMargins(12, 10, 12, 10)
        self.root.setSpacing(8)
        self._browser_focus = False
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search saved sources…")
        self.search.textChanged.connect(self.refresh)
        self.root.addWidget(self.search)

        workspace = QSplitter(Qt.Orientation.Horizontal)
        self.list = QListWidget()
        self.list.setMinimumWidth(190)
        self.list.currentRowChanged.connect(self.select)
        workspace.addWidget(self.list)

        right = QSplitter(Qt.Orientation.Vertical)
        right.setChildrenCollapsible(False)
        right.setHandleWidth(8)

        self.browser = ResearchBrowser()
        self.browser.setMinimumHeight(320)
        right.addWidget(self.browser)

        details = QWidget()
        self.details_panel = details
        details.setMinimumHeight(130)
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(8, 8, 0, 0)
        form = QFormLayout()
        self.url = QLineEdit()
        self.url.setPlaceholderText("Page address")
        self.notes = QTextEdit()
        self.notes.setPlaceholderText(
            "Your findings, key points, questions, and useful excerpts…"
        )
        form.addRow("Source URL", self.url)
        details_layout.addLayout(form)
        details_layout.addWidget(QLabel("Your notes"))
        details_layout.addWidget(self.notes, 1)
        self.links_panel = ResourceLinksPanel(db, lambda: self.resource_id)
        details_layout.addWidget(self.links_panel)
        right.addWidget(details)
        right.setStretchFactor(0, 5)
        right.setStretchFactor(1, 1)
        right.setCollapsible(0, False)
        right.setCollapsible(1, True)
        right.setSizes([760, 150])

        workspace.addWidget(right)
        workspace.setStretchFactor(0, 1)
        workspace.setStretchFactor(1, 4)
        workspace.setChildrenCollapsible(False)
        workspace.setCollapsible(0, False)
        workspace.setCollapsible(1, False)
        workspace.setMinimumHeight(500)
        self.root.addWidget(workspace, 1)

        row = QHBoxLayout()
        row.addWidget(self.status)
        row.addStretch()
        row.addWidget(btn("New source", self.new))
        row.addWidget(btn("Save current page", self.save_current_page))
        row.addWidget(btn("Save source", self.save, True))
        self.focus_button = btn("Focus browser", self.toggle_browser_focus)
        row.addWidget(self.focus_button)
        self.root.addLayout(row)

        self._visible_rows = []
        self.refresh()

    def toggle_browser_focus(self):
        self._browser_focus = not self._browser_focus
        focused = self._browser_focus
        self.page_heading.setVisible(not focused)
        self.page_hint.setVisible(not focused)
        self.title.setVisible(not focused)
        self.search.setVisible(not focused)
        self.list.setVisible(not focused)
        self.details_panel.setVisible(not focused)
        self.focus_button.setText("Exit browser focus" if focused else "Focus browser")
        self.status.setVisible(not focused)
        self.root.setContentsMargins(8, 8, 8, 8) if focused else self.root.setContentsMargins(12, 10, 12, 10)
        if focused:
            self.browser.setMinimumHeight(0)
            self.browser.setFocus()
        else:
            self.browser.setMinimumHeight(320)
            self.list.setMinimumWidth(190)

    def refresh(self, _query=None, selected_id=None):
        query = self.search.text().strip().casefold()
        self._visible_rows = []
        self.list.blockSignals(True)
        self.list.clear()
        for record in self.rows():
            try:
                data = json.loads(record["content"])
            except (TypeError, ValueError):
                data = {}
            searchable = " ".join((
                record["title"] or "",
                data.get("url", ""),
                data.get("notes", ""),
            )).casefold()
            if query and query not in searchable:
                continue
            self._visible_rows.append(record)
            self.list.addItem(record["title"])
        target = next(
            (i for i, record in enumerate(self._visible_rows)
             if record["id"] == selected_id),
            0 if self._visible_rows else -1,
        )
        self.list.setCurrentRow(target)
        self.list.blockSignals(False)
        if target >= 0:
            self.select(target)
        elif not self._visible_rows:
            self.resource_id = None
            self.title.clear()
            self.url.clear()
            self.notes.clear()

    def select(self, index):
        if not 0 <= index < len(self._visible_rows):
            return
        record = self._visible_rows[index]
        self.resource_id = record["id"]
        self.title.setText(record["title"])
        try:
            data = json.loads(record["content"])
        except (TypeError, ValueError):
            data = {}
        source_url = data.get("url", "")
        self.url.setText(source_url)
        self.notes.setPlainText(data.get("notes", ""))
        self.links_panel.refresh()
        if source_url:
            self.browser.load_url(source_url)

    def new(self):
        self.resource_id = None
        self.search.clear()
        self.list.setCurrentRow(-1)
        self.list.clearSelection()
        self.title.clear()
        self.url.clear()
        self.notes.clear()
        self.links_panel.refresh()
        self.status.setText("New research source")
        self.title.setFocus()

    def save(self):
        source_title = self.title.text().strip() or "Untitled source"
        self.title.setText(source_title)
        self.save_data(json.dumps({
            "url": self.url.text().strip(),
            "notes": self.notes.toPlainText(),
        }, ensure_ascii=False))
        self.refresh(selected_id=self.resource_id)
        self.links_panel.refresh()

    def save_current_page(self):
        current_url = self.browser.current_url()
        if not current_url or current_url == "about:blank":
            QMessageBox.information(
                self, "Save current page", "Open a website before saving it as a source."
            )
            return
        self.url.setText(current_url)
        page_title = self.browser.current_title().strip()
        if page_title:
            self.title.setText(page_title)
        self.save()


class PythonHighlighter(QSyntaxHighlighter):
    def __init__(self,doc):
        super().__init__(doc); self.rules=[]
        key=QTextCharFormat(); key.setForeground(QColor("#8db9ff")); key.setFontWeight(QFont.Weight.Bold)
        for word in "and as assert async await break class continue def del elif else except False finally for from global if import in is lambda None nonlocal not or pass raise return True try while with yield".split():
            self.rules.append((QRegularExpression(r"\b"+word+r"\b"),key))
        string=QTextCharFormat(); string.setForeground(QColor("#a6d7a8")); self.rules.append((QRegularExpression(r"""(['"]).*?\1"""),string))
        comment=QTextCharFormat(); comment.setForeground(QColor("#71879f")); self.rules.append((QRegularExpression(r"#[^\n]*"),comment))
        number=QTextCharFormat(); number.setForeground(QColor("#e7bd83")); self.rules.append((QRegularExpression(r"\b[0-9]+(\.[0-9]+)?\b"),number))
    def highlightBlock(self,text):
        for pattern,fmt in self.rules:
            it=pattern.globalMatch(text)
            while it.hasNext():
                m=it.next(); self.setFormat(m.capturedStart(),m.capturedLength(),fmt)

class CodeTextEditor(QWidget):
    def __init__(self,db):
        super().__init__(); self.db=db; root=QVBoxLayout(self); root.setContentsMargins(30,26,30,28); root.setSpacing(12)
        h=QLabel("Code & Text Editor"); h.setObjectName("PageTitle"); root.addWidget(h)
        d=QLabel("Tabbed local editor with file open/save, find/replace, zoom, line wrapping, and basic Python syntax highlighting."); d.setObjectName("Muted"); root.addWidget(d)
        bar=QToolBar(); bar.setMovable(False)
        for name,fn in [("New tab",self.new_tab),("Open",self.open_file),("Save",self.save_file),("Find",self.find),("Replace",self.replace),("Zoom +",lambda:self.zoom(1)),("Zoom −",lambda:self.zoom(-1)),("Word wrap",self.wrap)]:
            a=QAction(name,self); a.triggered.connect(fn); bar.addAction(a)
        root.addWidget(bar); self.tabs=QTabWidget(); self.tabs.setTabsClosable(True); self.tabs.tabCloseRequested.connect(self.close_tab); root.addWidget(self.tabs,1)
        self.status=QLabel("UTF-8 · Local files"); self.status.setObjectName("Muted"); root.addWidget(self.status); self.new_tab()
    def current(self): return self.tabs.currentWidget()
    def new_tab(self):
        e=QPlainTextEdit(); f=QFont("Cascadia Code"); f.setStyleHint(QFont.StyleHint.Monospace); e.setFont(f); e.file_path=None
        PythonHighlighter(e.document()); self.tabs.addTab(e,"Untitled"); self.tabs.setCurrentWidget(e)
    def close_tab(self,i):
        if self.tabs.count()>1: self.tabs.removeTab(i)
    def open_file(self):
        p,_=QFileDialog.getOpenFileName(self,"Open file","","Text/code files (*.py *.txt *.md *.json *.html *.css *.js *.sql *.yaml *.yml);;All files (*)")
        if not p: return
        try: data=Path(p).read_text(encoding="utf-8")
        except (OSError,UnicodeError) as ex: QMessageBox.warning(self,"Open failed",str(ex)); return
        self.new_tab(); e=self.current(); e.setPlainText(data); e.file_path=p; self.tabs.setTabText(self.tabs.currentIndex(),Path(p).name)
    def save_file(self):
        e=self.current()
        if not e: return
        p=e.file_path
        if not p: p,_=QFileDialog.getSaveFileName(self,"Save file","","All files (*)")
        if not p: return
        try: Path(p).write_text(e.toPlainText(),encoding="utf-8")
        except OSError as ex: QMessageBox.warning(self,"Save failed",str(ex)); return
        e.file_path=p; self.tabs.setTabText(self.tabs.currentIndex(),Path(p).name); self.status.setText("Saved · "+p)
    def find(self):
        e=self.current()
        if not e: return
        s,ok=QInputDialog.getText(self,"Find","Find:")
        if ok and s and not e.find(s):
            c=e.textCursor(); c.movePosition(c.MoveOperation.Start); e.setTextCursor(c); e.find(s)
    def replace(self):
        e=self.current()
        if not e: return
        s,ok=QInputDialog.getText(self,"Replace","Find:")
        if not ok or not s: return
        r,ok=QInputDialog.getText(self,"Replace","Replace with:")
        if ok: e.setPlainText(e.toPlainText().replace(s,r))
    def zoom(self,n):
        e=self.current()
        if e:
            f=e.font(); f.setPointSize(max(7,min(28,f.pointSize()+n))); e.setFont(f)
    def wrap(self):
        e=self.current()
        if e: e.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap if e.lineWrapMode()==QPlainTextEdit.LineWrapMode.WidgetWidth else QPlainTextEdit.LineWrapMode.WidgetWidth)
