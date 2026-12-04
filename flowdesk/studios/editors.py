"""Functional local editors for Flowdesk."""
import json, re, uuid
from pathlib import Path
from PySide6.QtCore import Qt, QRegularExpression, QUrl
from PySide6.QtGui import QAction, QColor, QDesktopServices, QFont, QSyntaxHighlighter, QTextCharFormat, QTextListFormat
from flowdesk.studios.advanced_tools import create_advanced_panel
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QTextEdit,QPlainTextEdit,QToolBar,QMessageBox,QFileDialog,QTabWidget,QPushButton,QListWidget,QSplitter,QFormLayout,QInputDialog,QComboBox)

def btn(text, slot, primary=False):
    b=QPushButton(text); b.setObjectName("Primary" if primary else "Secondary"); b.clicked.connect(slot); return b

class StoreEditor(QWidget):
    kind="resource"
    def __init__(self, db, title, hint):
        super().__init__(); self.db=db; self.resource_id=None
        root=QVBoxLayout(self); root.setContentsMargins(30,26,30,28); root.setSpacing(12)
        h=QLabel(title); h.setObjectName("PageTitle"); root.addWidget(h)
        d=QLabel(hint); d.setObjectName("Muted"); root.addWidget(d)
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
    kind="note"
    def __init__(self,db):
        super().__init__(db,"Notes Studio","Rich-text notes with formatting, headings, lists, and local saving.")
        bar=QToolBar()
        bar.setObjectName("StudioToolbar")
        bar.setMovable(False)
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        for name,fn in [("Bold",self.bold),("Italic",self.italic),("Underline",self.underline),("H1",lambda:self.set_heading(1)),("H2",lambda:self.set_heading(2)),("Bullets",self.bullets)]:
            a=QAction(name,self); a.triggered.connect(fn); bar.addAction(a)
        self.root.addWidget(bar)
        self.editor=QTextEdit()
        self.editor.setObjectName("RichTextEditor")
        self.editor.setPlaceholderText("Start writing…\n\nCapture an idea, make a plan, or collect your thoughts.")
        self.editor.setAcceptRichText(True)
        self.root.addWidget(self.editor,1)
        self.advanced_panel=create_advanced_panel('notes',self)
        self.root.addWidget(self.advanced_panel)
        row=QHBoxLayout(); row.addWidget(self.status); row.addStretch(); row.addWidget(btn("New",self.new)); row.addWidget(btn("Save note",self.save,True)); self.root.addLayout(row)
        data=self.latest()
        if data: self.editor.setHtml(data)
    def bold(self):
        f=self.editor.currentCharFormat(); f.setFontWeight(QFont.Weight.Normal if f.fontWeight()==QFont.Weight.Bold else QFont.Weight.Bold); self.editor.mergeCurrentCharFormat(f)
    def italic(self):
        f=self.editor.currentCharFormat(); f.setFontItalic(not f.fontItalic()); self.editor.mergeCurrentCharFormat(f)
    def underline(self):
        f=self.editor.currentCharFormat(); f.setFontUnderline(not f.fontUnderline()); self.editor.mergeCurrentCharFormat(f)
    def set_heading(self,n):
        from PySide6.QtGui import QTextBlockFormat
        c=self.editor.textCursor(); f=QTextBlockFormat(); f.setHeadingLevel(n); c.setBlockFormat(f)
    def bullets(self):
        f=QTextListFormat(); f.setStyle(QTextListFormat.Style.ListDisc); self.editor.textCursor().insertList(f)
    def new(self): self.resource_id=None; self.title.clear(); self.editor.clear(); self.status.setText("New note")
    def save(self): self.save_data(self.editor.toHtml())

class ResearchEditor(StoreEditor):
    kind="research-source"
    def __init__(self,db):
        super().__init__(db,"Research Center","Keep source links, reference details, and your own findings together.")
        split=QSplitter(); self.list=QListWidget(); self.list.currentRowChanged.connect(self.select); split.addWidget(self.list)
        formhost=QWidget(); form=QFormLayout(formhost); self.source=QLineEdit(); self.url=QLineEdit(); self.url.setPlaceholderText("https://…"); self.notes=QTextEdit()
        form.addRow("Source title",self.source); form.addRow("URL",self.url); form.addRow("Notes",self.notes); split.addWidget(formhost); self.root.addWidget(split,1)
        row=QHBoxLayout(); row.addWidget(self.status); row.addStretch()
        row.addWidget(btn("New source",self.new)); row.addWidget(btn("Open URL",self.open_url)); row.addWidget(btn("Save source",self.save,True)); self.root.addLayout(row)
        self.refresh()
    def refresh(self):
        self._rows=self.rows(); self.list.clear()
        for r in self._rows: self.list.addItem(r["title"])
        if self._rows: self.list.setCurrentRow(0)
    def select(self,i):
        if 0<=i<len(getattr(self,"_rows",[])):
            r=self._rows[i]; self.resource_id=r["id"]; self.title.setText(r["title"])
            try: d=json.loads(r["content"])
            except ValueError: d={}
            self.source.setText(d.get("source","")); self.url.setText(d.get("url","")); self.notes.setPlainText(d.get("notes",""))
    def new(self):
        self.resource_id=None; self.title.clear(); self.source.clear(); self.url.clear(); self.notes.clear(); self.status.setText("New source")
    def save(self):
        title=self.source.text().strip() or "Untitled source"; self.title.setText(title)
        self.save_data(json.dumps({"source":title,"url":self.url.text().strip(),"notes":self.notes.toPlainText()},ensure_ascii=False)); self.refresh()
    def open_url(self):
        u=self.url.text().strip()
        if u:
            if not u.lower().startswith(("http://","https://")): u="https://"+u
            QDesktopServices.openUrl(QUrl(u))

class PseudocodeEditor(StoreEditor):
    kind="pseudocode"
    DEFAULT_TEMPLATE = "ALGORITHM: Name\nINPUT: \nOUTPUT: \n\nBEGIN\n    // Write your steps here\nEND"
    def __init__(self,db):
        super().__init__(db,"Pseudocode Studio","Write structured algorithms with reusable templates.")
        bar=QToolBar()
        bar.setObjectName("StudioToolbar")
        bar.setMovable(False)
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.templates=QComboBox()
        self.templates.setMinimumWidth(170)
        self.templates.addItems(["Insert a template…","Algorithm","If / Else","Loop","Function"])
        bar.addWidget(self.templates)
        a=QAction("Insert template",self); a.triggered.connect(self.insert_template); bar.addAction(a)
        self.root.addWidget(bar)
        self.editor=QPlainTextEdit()
        self.editor.setObjectName("PseudocodeEditor")
        self.editor.setPlaceholderText("ALGORITHM: Name\nINPUT: …\nOUTPUT: …\n\nBEGIN\n    // Write your steps here\nEND")
        f=QFont("Cascadia Code", 10)
        f.setStyleHint(QFont.StyleHint.Monospace)
        self.editor.setFont(f)
        self.editor.setTabStopDistance(self.editor.fontMetrics().horizontalAdvance("    "))
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.root.addWidget(self.editor,1)
        self.advanced_panel=create_advanced_panel('pseudocode',self)
        self.root.addWidget(self.advanced_panel)
        row=QHBoxLayout(); row.addWidget(self.status); row.addStretch(); row.addWidget(btn("New",self.new)); row.addWidget(btn("Load latest",self.load)); row.addWidget(btn("Save draft",self.save,True)); self.root.addLayout(row)
        data=self.latest()
        if data is not None and data.strip():
            self.editor.setPlainText(data)
        else:
            self.editor.setPlainText(self.DEFAULT_TEMPLATE)
    def new(self):
        self.resource_id=None
        self.title.clear()
        self.editor.setPlainText(self.DEFAULT_TEMPLATE)
        self.status.setText("New pseudocode draft")
    def insert_template(self):
        t={"Algorithm":"ALGORITHM: Name\nINPUT: \nOUTPUT: \n\nBEGIN\n    \nEND","If / Else":"IF condition THEN\n    \nELSE\n    \nEND IF","Loop":"FOR each item IN collection DO\n    \nEND FOR","Function":"FUNCTION name(parameters)\n    \n    RETURN result\nEND FUNCTION"}.get(self.templates.currentText())
        if t: self.editor.insertPlainText(t)
    def load(self):
        d=self.latest()
        if d is not None: self.editor.setPlainText(d)
    def save(self): self.save_data(self.editor.toPlainText())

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
