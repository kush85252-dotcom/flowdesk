"""Functional local editors for Flowdesk."""
import json, re, uuid
from pathlib import Path
from PySide6.QtCore import Qt, QRegularExpression, QUrl
from PySide6.QtGui import QAction, QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextListFormat
from flowdesk.studios.advanced_tools import create_advanced_panel
from flowdesk.studios.research_browser import ResearchBrowser
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QTextEdit,QPlainTextEdit,QToolBar,QMessageBox,QFileDialog,QTabWidget,QPushButton,QListWidget,QSplitter,QFormLayout,QInputDialog,QFrame)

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

class NotesEditor(StoreEditor):
    """Library-first notes workspace with rich-text and Markdown editing."""

    kind = "note"

    def __init__(self, db):
        super().__init__(
            db, "Notes Studio",
            "A focused writing space for notes, plans, and connected thoughts."
        )
        self._loading_note = False
        self._markdown_mode = False
        self._visible_notes = []

        self.root.setContentsMargins(14, 12, 14, 12)
        self.root.setSpacing(10)

        heading = QHBoxLayout()
        heading.addWidget(self.page_heading)
        heading.addStretch()
        heading.addWidget(btn("＋  New note", self.new, True))
        self.root.insertLayout(0, heading)
        self.page_hint.setVisible(False)
        self.title.setVisible(False)

        workspace = QSplitter(Qt.Orientation.Horizontal)
        workspace.setChildrenCollapsible(False)
        workspace.setHandleWidth(7)

        library = QFrame()
        library.setObjectName("Panel")
        library.setMinimumWidth(220)
        library.setMaximumWidth(330)
        library_layout = QVBoxLayout(library)
        library_layout.setContentsMargins(12, 12, 12, 12)
        library_layout.setSpacing(9)
        library_layout.addWidget(QLabel("YOUR LIBRARY"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Find a note…")
        self.search.textChanged.connect(self.refresh_notes)
        library_layout.addWidget(self.search)
        self.note_list = QListWidget()
        self.note_list.currentRowChanged.connect(self.select_note)
        library_layout.addWidget(self.note_list, 1)
        self.library_count = QLabel("0 notes")
        self.library_count.setObjectName("Muted")
        library_layout.addWidget(self.library_count)
        workspace.addWidget(library)

        writing = QWidget()
        writing_layout = QVBoxLayout(writing)
        writing_layout.setContentsMargins(10, 0, 0, 0)
        writing_layout.setSpacing(9)

        self.title.setVisible(True)
        self.title.setPlaceholderText("Untitled note")
        self.title.setMinimumHeight(46)
        writing_layout.addWidget(self.title)

        controls = QHBoxLayout()
        for text, callback in (
            ("B", self.bold), ("I", self.italic), ("U", self.underline),
            ("H1", lambda: self.set_heading(1)),
            ("H2", lambda: self.set_heading(2)),
            ("• List", self.bullets),
        ):
            control = btn(text, callback)
            control.setMinimumWidth(42)
            controls.addWidget(control)
        controls.addStretch()
        self.mode_button = btn("Rich text", self.toggle_mode)
        controls.addWidget(self.mode_button)
        writing_layout.addLayout(controls)

        self.editor = QTextEdit()
        self.editor.setObjectName("RichTextEditor")
        self.editor.setAcceptRichText(True)
        self.editor.setPlaceholderText(
            "Start with a thought…\n\nWrite freely. Your notes stay on this device."
        )
        writing_layout.addWidget(self.editor, 1)

        footer = QHBoxLayout()
        footer.addWidget(self.status)
        footer.addStretch()
        self.word_count = QLabel("0 words")
        self.word_count.setObjectName("Muted")
        footer.addWidget(self.word_count)
        writing_layout.addLayout(footer)
        workspace.addWidget(writing)
        workspace.setStretchFactor(0, 1)
        workspace.setStretchFactor(1, 3)
        workspace.setSizes([270, 850])
        self.root.addWidget(workspace, 1)

        self.advanced_panel = create_advanced_panel("notes", self)
        self.root.addWidget(self.advanced_panel)

        from PySide6.QtCore import QTimer
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setSingleShot(True)
        self._autosave_timer.setInterval(900)
        self._autosave_timer.timeout.connect(self.save)
        self.editor.textChanged.connect(self._schedule_save)
        self.title.textChanged.connect(self._schedule_save)
        self.editor.textChanged.connect(self._update_word_count)

        self.refresh_notes()
        if self._visible_notes:
            self.note_list.setCurrentRow(0)
        else:
            self.new()

    def _schedule_save(self):
        if not self._loading_note and (self.resource_id or self.title.text().strip() or self.editor.toPlainText().strip()):
            self.status.setText("Changes pending…")
            self._autosave_timer.start()

    def _update_word_count(self):
        words = len(self.editor.toPlainText().split())
        self.word_count.setText(f"{words} words")

    def refresh_notes(self, _query=None, selected_id=None):
        query = self.search.text().strip().casefold()
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT id, title, content FROM resources "
                "WHERE resource_type='note' ORDER BY updated_at DESC"
            ).fetchall()
        self._visible_notes = [
            row for row in rows
            if not query or query in (row["title"] or "").casefold()
            or query in (row["content"] or "").casefold()
        ]
        self.note_list.blockSignals(True)
        self.note_list.clear()
        for row in self._visible_notes:
            self.note_list.addItem(row["title"] or "Untitled")
        self.library_count.setText(
            f"{len(self._visible_notes)} note" + ("" if len(self._visible_notes) == 1 else "s")
        )
        target = next(
            (i for i, row in enumerate(self._visible_notes) if row["id"] == selected_id),
            0 if self._visible_notes else -1,
        )
        self.note_list.setCurrentRow(target)
        self.note_list.blockSignals(False)
        if target >= 0:
            self.select_note(target)

    def select_note(self, index):
        if not 0 <= index < len(self._visible_notes):
            return
        self._autosave_timer.stop()
        row = self._visible_notes[index]
        self._loading_note = True
        self.resource_id = row["id"]
        self.title.setText(row["title"] or "")
        content = row["content"] or ""
        if content.lstrip().startswith("<"):
            self._markdown_mode = False
            self.editor.setHtml(content)
        else:
            self._markdown_mode = True
            self.editor.setMarkdown(content)
        self.mode_button.setText("Markdown" if self._markdown_mode else "Rich text")
        self.status.setText("Saved on this device")
        self._loading_note = False
        self._update_word_count()

    def toggle_mode(self):
        self._autosave_timer.stop()
        if self._markdown_mode:
            markdown = self.editor.toPlainText()
            self.editor.setMarkdown(markdown)
            self._markdown_mode = False
            self.mode_button.setText("Rich text")
        else:
            markdown = self.editor.toMarkdown()
            self.editor.setPlainText(markdown)
            self._markdown_mode = True
            self.mode_button.setText("Markdown")
        self._schedule_save()

    def bold(self):
        if self._markdown_mode:
            self._wrap_selection("**")
            return
        f = self.editor.currentCharFormat()
        f.setFontWeight(
            QFont.Weight.Normal if f.fontWeight() == QFont.Weight.Bold
            else QFont.Weight.Bold
        )
        self.editor.mergeCurrentCharFormat(f)

    def italic(self):
        if self._markdown_mode:
            self._wrap_selection("*")
            return
        f = self.editor.currentCharFormat()
        f.setFontItalic(not f.fontItalic())
        self.editor.mergeCurrentCharFormat(f)

    def underline(self):
        if self._markdown_mode:
            return
        f = self.editor.currentCharFormat()
        f.setFontUnderline(not f.fontUnderline())
        self.editor.mergeCurrentCharFormat(f)

    def _wrap_selection(self, marker):
        cursor = self.editor.textCursor()
        selected = cursor.selectedText()
        if not selected:
            return
        cursor.insertText(f"{marker}{selected}{marker}")
        self.editor.setTextCursor(cursor)

    def set_heading(self, level):
        if self._markdown_mode:
            cursor = self.editor.textCursor()
            cursor.movePosition(cursor.MoveOperation.StartOfBlock)
            cursor.insertText("#" * level + " ")
            return
        from PySide6.QtGui import QTextBlockFormat
        cursor = self.editor.textCursor()
        block = QTextBlockFormat()
        block.setHeadingLevel(level)
        cursor.setBlockFormat(block)

    def bullets(self):
        if self._markdown_mode:
            cursor = self.editor.textCursor()
            cursor.insertText("- ")
            return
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
        self.mode_button.setText("Rich text")
        self.status.setText("New note · autosave enabled")
        self._loading_note = False
        self.note_list.clearSelection()
        self.title.setFocus()
        self._update_word_count()

    def save(self):
        if self._loading_note:
            return
        self._autosave_timer.stop()
        title = self.title.text().strip() or "Untitled"
        self.title.setText(title)
        content = self.editor.toPlainText() if self._markdown_mode else self.editor.toHtml()
        self.save_data(content)
        self.refresh_notes(selected_id=self.resource_id)

class ResearchEditor(StoreEditor):
    """Research library paired with a real embedded web browser."""

    kind = "research-source"

    def __init__(self, db):
        super().__init__(db, "Research Studio", "A browser-led research desk. Browse, collect sources, and write findings in one workspace.")
        self.root.setContentsMargins(10, 8, 10, 10)
        self.root.setSpacing(8)
        self._browser_focus = False
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search your source library…")
        self.search.textChanged.connect(self.refresh)
        top.addWidget(self.search, 1)
        top.addWidget(btn("New source", self.new))
        top.addWidget(btn("Save page", self.save_current_page, True))
        top.addWidget(btn("Save source", self.save, True))
        self.focus_button = btn("Focus browser", self.toggle_browser_focus)
        top.addWidget(self.focus_button)
        self.root.addLayout(top)
        workspace = QSplitter(Qt.Orientation.Horizontal)
        workspace.setChildrenCollapsible(False)
        workspace.setHandleWidth(7)
        library = QFrame()
        library.setObjectName("Panel")
        library.setMinimumWidth(190)
        library.setMaximumWidth(290)
        lib = QVBoxLayout(library)
        lib.setContentsMargins(10, 10, 10, 10)
        lib.addWidget(QLabel("SOURCE LIBRARY"))
        self.list = QListWidget()
        self.list.setMinimumWidth(170)
        self.list.currentRowChanged.connect(self.select)
        lib.addWidget(self.list, 1)
        self.library_count = QLabel("Saved sources")
        self.library_count.setObjectName("Muted")
        lib.addWidget(self.library_count)
        workspace.addWidget(library)
        desk = QSplitter(Qt.Orientation.Vertical)
        desk.setChildrenCollapsible(False)
        desk.setHandleWidth(7)
        browser_frame = QFrame()
        browser_frame.setObjectName("Panel")
        browser_layout = QVBoxLayout(browser_frame)
        browser_layout.setContentsMargins(10, 10, 10, 10)
        browser_layout.addWidget(QLabel("BROWSER"))
        self.browser = ResearchBrowser()
        self.browser.setMinimumHeight(260)
        browser_layout.addWidget(self.browser, 1)
        desk.addWidget(browser_frame)
        notes_frame = QFrame()
        notes_frame.setObjectName("Panel")
        notes_layout = QVBoxLayout(notes_frame)
        notes_layout.setContentsMargins(12, 10, 12, 10)
        head = QHBoxLayout()
        head.addWidget(QLabel("SOURCE NOTES"))
        head.addStretch()
        self.status.setObjectName("Muted")
        head.addWidget(self.status)
        notes_layout.addLayout(head)
        self.title.setPlaceholderText("Source title")
        self.url = QLineEdit()
        self.url.setPlaceholderText("Source URL")
        notes_layout.addWidget(self.title)
        notes_layout.addWidget(self.url)
        self.notes = QTextEdit()
        self.notes.setPlaceholderText("Capture findings, useful excerpts, questions, and next steps…")
        notes_layout.addWidget(self.notes, 1)
        desk.addWidget(notes_frame)
        desk.setStretchFactor(0, 5)
        desk.setStretchFactor(1, 2)
        desk.setSizes([610, 210])
        workspace.addWidget(desk)
        workspace.setStretchFactor(0, 0)
        workspace.setStretchFactor(1, 1)
        workspace.setSizes([235, 1000])
        self.root.addWidget(workspace, 1)
        self._visible_rows = []
        self.refresh()

    def toggle_browser_focus(self):
        self._browser_focus = not self._browser_focus
        focused = self._browser_focus
        self.search.setVisible(not focused)
        self.list.setVisible(not focused)
        self.title.setVisible(not focused)
        self.url.setVisible(not focused)
        self.notes.setVisible(not focused)
        self.focus_button.setText("Exit browser focus" if focused else "Focus browser")
        self.browser.setFocus()
        self.root.setContentsMargins(6, 6, 6, 6) if focused else self.root.setContentsMargins(10, 8, 10, 10)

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
        if hasattr(self, 'library_count'):
            self.library_count.setText(str(len(self._visible_rows)) + ' saved source(s)')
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
