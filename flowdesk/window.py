"""Main Flowdesk window and polished workspace dashboard."""
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from pathlib import Path

from PySide6.QtGui import QAction, QKeySequence, QIcon
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow, QGraphicsView,
    QGraphicsOpacityEffect, QInputDialog, QLineEdit, QMenu, QPushButton,
    QStackedWidget, QToolBar, QVBoxLayout, QWidget, QDialog,
    QListWidget, QTextEdit, QMessageBox,
)
from flowdesk.database import Database
from flowdesk.recovery import RecoveryManager
from flowdesk.settings_manager import SettingsManager
from flowdesk.settings_page import SettingsPage
from flowdesk.studios.flowchart import FlowchartStudio
from flowdesk.studios.editors import NotesEditor, ResearchEditor
from flowdesk.studios.idea_vault import IdeaVaultStudio


STYLESHEET = """
* { font-family: "Segoe UI"; }
QMainWindow, QWidget#Root, QWidget#Content { background: #0d1420; color: #e7edf7; }
QWidget { color: #e7edf7; }
QFrame#Sidebar {
    background: #0f1927;
    border-right: 1px solid #26364b;
}
QLabel#BrandMark {
    background: #4f8cff; color: #ffffff; border-radius: 11px;
    font-size: 18px; font-weight: 800; min-width: 38px; max-width: 38px;
    min-height: 38px; max-height: 38px; qproperty-alignment: AlignCenter;
}
QLabel#Brand { font-size: 20px; font-weight: 750; color: #f4f7ff; }
QLabel#Tagline { color: #a6b7cd; font-size: 9px; font-weight: 700; letter-spacing: 2px; }
QLabel#SectionLabel {
    color: #a4b6cd; font-size: 9px; font-weight: 800;
    padding: 16px 10px 7px; letter-spacing: 1.5px;
}
QPushButton#NavButton {
    background: transparent; color: #bdcadd; border: 0; border-radius: 9px;
    padding: 11px 12px; text-align: left; font-size: 12px; font-weight: 600;
}
QPushButton#NavButton:hover { background: #1a2b42; color: #edf4ff; padding-left: 16px; }
QPushButton#NavButton:checked {
    background: #1b3555; color: #9bc4ff; border: 1px solid #355a86;
    border-left: 3px solid #62a0ff; padding-left: 9px;
}
QFrame#SidebarFooter {
    background: #142238; border: 1px solid #263b59; border-radius: 12px;
}
QLabel#FooterTitle { color: #dce8fb; font-size: 11px; font-weight: 700; }
QLabel#FooterText { color: #b2c2d7; font-size: 10px; }
QWidget#Content { background: #0d1420; }
QFrame#Topbar {
    background: #111d2d; border: 1px solid #26384f; border-radius: 13px;
}
QLineEdit#GlobalSearch {
    background: #0b1523; border: 1px solid #2b405c; border-radius: 9px;
    color: #e7edf7; padding: 9px 13px; min-width: 250px; max-width: 360px;
}
QLineEdit#GlobalSearch:focus { border: 1px solid #568fe8; background: #101e30; }
QLabel#Breadcrumb { color: #c1cee0; font-size: 12px; font-weight: 600; }
QPushButton#IconButton {
    background: #1a293d; border: 1px solid #2b3c53; border-radius: 9px;
    color: #b7c8df; padding: 8px 11px; font-size: 12px;
}
QPushButton#IconButton:hover { background: #243953; color: white; }
QPushButton#Primary {
    background: #4c8df6; color: #ffffff; border: 1px solid #69a0ff;
    border-radius: 9px; padding: 10px 15px; font-size: 11px; font-weight: 700;
}
QPushButton#Primary:hover { background: #67a0ff; }
QPushButton#Secondary {
    background: #19283b; color: #d5e2f4; border: 1px solid #2b405c;
    border-radius: 9px; padding: 10px 14px; font-size: 11px; font-weight: 650;
}
QPushButton#Secondary:hover { background: #223751; }
QLabel#Eyebrow { color: #79aaff; font-size: 9px; font-weight: 800; letter-spacing: 2px; }
QLabel#HeroTitle { color: #f1f6ff; font-size: 29px; font-weight: 750; }
QLabel#HeroCopy { color: #b7c6da; font-size: 12px; }
QFrame#Hero {
    background: #152842; border: 1px solid #29476d; border-radius: 17px;
}
QLabel#HeroPill {
    background: #203d61; color: #a9cbff; border: 1px solid #355b89;
    border-radius: 10px; padding: 6px 9px; font-size: 9px; font-weight: 800;
}
QFrame#Panel, QFrame#StudioCard {
    background: #121e2e; border: 1px solid #223249; border-radius: 14px;
}
QFrame#StudioCard:hover { border: 1px solid #426a9e; background: #16263a; }
QLabel#PanelTitle { color: #eaf1fc; font-size: 13px; font-weight: 700; }
QLabel#PanelHint { color: #adbed3; font-size: 10px; }
QLabel#CardIcon {
    background: #1d3554; color: #8db9ff; border-radius: 10px;
    min-width: 35px; max-width: 35px; min-height: 35px; max-height: 35px;
    font-size: 16px; font-weight: 700; qproperty-alignment: AlignCenter;
}
QLabel#CardTitle { color: #e8f0fc; font-size: 12px; font-weight: 700; }
QLabel#CardCopy { color: #adbed3; font-size: 10px; }
QLabel#StatValue { color: #f0f5ff; font-size: 21px; font-weight: 750; }
QLabel#StatCaption { color: #aebfd4; font-size: 9px; font-weight: 650; }
QLabel#PageTitle { color: #f1f6ff; font-size: 24px; font-weight: 750; }
QLabel#Muted { color: #b3c3d8; font-size: 11px; }
QFrame#PlaceholderHero {
    background: #14253b; border: 1px solid #29415f; border-radius: 16px;
}
/* Keep secondary copy, settings text, menus and dialogs readable on the dark surface. */
QLabel#SettingsTitle, QLabel#SettingsFieldLabel {
    color: #e4edf9;
    font-size: 13px;
    font-weight: 700;
}
QLabel#SettingsHint, QLabel#SettingsPath {
    color: #b3c3d8;
    font-size: 11px;
}
QCheckBox, QRadioButton {
    color: #dce6f4;
    spacing: 8px;
}
QCheckBox:disabled, QRadioButton:disabled {
    color: #9aabc2;
}
QLineEdit, QTextEdit, QPlainTextEdit {
    placeholder-text-color: #9aadc5;
}
QMenu {
    background: #142238;
    color: #e7edf7;
    border: 1px solid #36506f;
    padding: 5px;
}
QMenu::item {
    color: #e0e9f6;
    padding: 7px 24px;
    border-radius: 5px;
}
QMenu::item:selected {
    background: #25466d;
    color: #ffffff;
}
QMessageBox, QMessageBox QLabel {
    background: #111e2e;
    color: #e7edf7;
}
/* QMessageBox and dialog action buttons need an explicit readable palette.
   Without this, the platform style can pair a light button with inherited
   light text, making the standard OK/Cancel labels nearly invisible. */
QMessageBox QPushButton, QDialogButtonBox QPushButton {
    background: #263b55;
    color: #f4f7ff;
    border: 1px solid #496789;
    border-radius: 7px;
    padding: 7px 18px;
    font-weight: 650;
}
QMessageBox QPushButton:hover, QDialogButtonBox QPushButton:hover {
    background: #345477;
    color: #ffffff;
    border-color: #6b96c5;
}
QMessageBox QPushButton:pressed, QDialogButtonBox QPushButton:pressed {
    background: #1b2d43;
    color: #ffffff;
}
QMessageBox QPushButton:disabled, QDialogButtonBox QPushButton:disabled {
    background: #202c3b;
    color: #9aabc2;
    border-color: #35465b;
}
QDialog, QDialog QWidget {
    color: #e7edf7;
}
\nQScrollArea { border: 0; background: transparent; }

/* Shared dark controls used by the workspace editors. */
QLineEdit, QTextEdit, QPlainTextEdit, QListWidget, QComboBox {
    background: #0b1523;
    color: #e7edf7;
    border: 1px solid #2a3b52;
    border-radius: 9px;
    padding: 9px 11px;
    selection-background-color: #315b91;
    selection-color: #ffffff;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QListWidget:focus, QComboBox:focus {
    border: 1px solid #568fe8;
}
QLineEdit#DocumentTitle {
    background: #14243a;
    border: 1px solid #2d4665;
    color: #f1f6ff;
    font-size: 13px;
    font-weight: 650;
    padding: 10px 13px;
}
QTextEdit#RichTextEditor {
    background: #101b2a;
    border: 1px solid #26384f;
    border-radius: 12px;
    padding: 18px 20px;
    font-size: 13px;
    line-height: 1.5;
}
QToolBar#StudioToolbar {
    background: #142238;
    border: 1px solid #263b56;
    border-radius: 10px;
    spacing: 5px;
    padding: 5px;
}
QToolBar#StudioToolbar QToolButton {
    background: transparent;
    color: #c6d5e9;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 7px 11px;
    font-size: 11px;
    font-weight: 650;
}
QToolBar#StudioToolbar QToolButton:hover {
    background: #243b59;
    border-color: #36577e;
    color: #ffffff;
}
QToolBar#StudioToolbar::separator {
    background-color: #36506f;
    width: 1px;
    margin: 4px 6px;
}
QComboBox {
    min-height: 20px;
    padding-right: 26px;
}
QComboBox::drop-down {
    border: 0;
    width: 24px;
}
QComboBox QAbstractItemView {
    background: #142238;
    color: #e7edf7;
    border: 1px solid #36506f;
    selection-background-color: #25466d;
    padding: 5px;
}
QListWidget {
    padding: 5px;
    outline: 0;
}
QListWidget::item {
    color: #c7d6e9;
    border-radius: 7px;
    padding: 9px 8px;
    margin: 2px 0;
}
QListWidget::item:hover { background: #1a2c43; }
QListWidget::item:selected {
    background: #203d61;
    color: #eaf3ff;
}
QFrame#Panel {
    background: #111e2e;
    border: 1px solid #26384f;
    border-radius: 12px;
}
QGraphicsView#MindMapCanvas {
    background: #0c1421;
    border: 1px solid #26384f;
    border-radius: 12px;
}
QSplitter::handle {
    background: #0d1420;
    width: 5px;
}
QSplitter::handle:hover { background: #416a9d; }
QScrollBar:vertical {
    background: #0d1725;
    width: 10px;
    margin: 3px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #344a65;
    min-height: 28px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover { background: #5278a5; }
QScrollBar:horizontal {
    background: #0d1725;
    height: 10px;
    margin: 3px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #344a65;
    min-width: 28px;
    border-radius: 5px;
}
QToolTip {
    background: #1b2c43;
    color: #f0f5ff;
    border: 1px solid #3a5576;
    padding: 5px 7px;
}

/* V2 visual system: a quieter graphite shell with sharper studio identity. */
QMainWindow, QWidget#Root, QWidget#Content { background: #090f18; color: #e6edf7; }
QFrame#Sidebar { background: #0b131f; border-right: 1px solid #1d2b3d; }
QLabel#BrandMark { background: #70a7ff; color: #07111e; border-radius: 12px; font-size: 19px; font-weight: 900; }
QLabel#Brand { font-size: 22px; font-weight: 800; letter-spacing: -0.5px; color: #f3f7ff; }
QLabel#Tagline { color: #7488a2; font-size: 9px; font-weight: 800; letter-spacing: 2px; }
QLabel#SectionLabel { color: #60748e; font-size: 9px; font-weight: 850; letter-spacing: 1.8px; padding: 18px 11px 8px; }
QPushButton#NavButton { background: transparent; color: #91a2b8; border: 1px solid transparent; border-radius: 10px; padding: 12px 13px; text-align: left; font-size: 12px; font-weight: 650; }
QPushButton#NavButton:hover { background: #131f2e; color: #eef5ff; padding-left: 16px; }
QPushButton#NavButton:checked { background: #172a40; color: #a9ccff; border: 1px solid #294768; border-left: 3px solid #78adff; padding-left: 10px; }
QFrame#SidebarFooter { background: #101d2c; border: 1px solid #20344c; border-radius: 13px; }
QLabel#FooterTitle { color: #dce9fa; font-size: 10px; font-weight: 800; }
QLabel#FooterText { color: #8296b0; font-size: 10px; }
QFrame#Topbar { background: #0e1927; border: 1px solid #1e3045; border-radius: 12px; }
QLineEdit#GlobalSearch { background: #09131f; border: 1px solid #263a52; border-radius: 10px; color: #edf4ff; padding: 10px 14px; min-width: 290px; max-width: 390px; }
QLineEdit#GlobalSearch:focus { border: 1px solid #6da5fa; background: #101e2e; }
QLabel#Breadcrumb { color: #e4edf9; font-size: 13px; font-weight: 750; }
QPushButton#IconButton { background: #142338; border: 1px solid #2a405b; border-radius: 9px; color: #b8cbe3; padding: 9px 12px; font-size: 11px; font-weight: 650; }
QPushButton#IconButton:hover { background: #1c3450; color: #fff; }
QPushButton#Primary { background: #75aaff; color: #081321; border: 1px solid #91bbff; border-radius: 9px; padding: 10px 15px; font-size: 11px; font-weight: 800; }
QPushButton#Primary:hover { background: #a0c5ff; }
QPushButton#Secondary { background: #142235; color: #c9d8eb; border: 1px solid #2a4059; border-radius: 9px; padding: 9px 13px; font-size: 11px; font-weight: 650; }
QPushButton#Secondary:hover { background: #1b3049; border-color: #46688f; }
QLabel#HeroTitle { color: #f2f6fc; font-size: 31px; font-weight: 800; letter-spacing: -0.8px; }
QFrame#Hero { background: #12243a; border: 1px solid #2b4a6d; border-radius: 18px; }
QFrame#Panel, QFrame#StudioCard { background: #0f1a28; border: 1px solid #203147; border-radius: 14px; }
QFrame#StudioCard:hover { border: 1px solid #527db0; background: #142438; }
QLabel#PageTitle { color: #f1f5fb; font-size: 25px; font-weight: 800; letter-spacing: -0.5px; }
QLabel#Muted { color: #91a3ba; font-size: 11px; }
QToolBar#StudioToolbar { background: #0e1a29; border: 1px solid #1e3045; border-radius: 11px; spacing: 7px; padding: 6px 8px; }
QToolBar#StudioToolbar QToolButton { background: #142338; color: #b9cbe0; border: 1px solid #243a53; border-radius: 7px; padding: 7px 12px; font-size: 11px; font-weight: 650; }
QToolBar#StudioToolbar QToolButton:hover { background: #203a58; border-color: #4a719d; color: #fff; }
QLineEdit, QTextEdit, QPlainTextEdit, QListWidget, QComboBox { background: #09131f; color: #e5edf8; border: 1px solid #26384e; border-radius: 9px; padding: 9px 11px; selection-background-color: #315b91; }
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QListWidget:focus, QComboBox:focus { border: 1px solid #649be5; }
QTextEdit#RichTextEditor { background: #0b1521; border: 1px solid #1e3045; border-radius: 13px; padding: 22px 26px; font-size: 14px; }
QGraphicsView#MindMapCanvas { background: #080f18; border: 1px solid #1d2d40; border-radius: 12px; }
QSplitter::handle { background: #0a121d; width: 5px; }
QSplitter::handle:hover { background: #416a9d; }
QScrollBar:vertical { background: #0a121d; width: 9px; margin: 3px; border-radius: 4px; }
QScrollBar::handle:vertical { background: #2b4059; min-height: 28px; border-radius: 4px; }
QScrollBar::handle:vertical:hover { background: #496b91; }
\n"""


def make_label(text, object_name=None):
    label = QLabel(text)
    if object_name:
        label.setObjectName(object_name)
    return label


def make_button(text, object_name="Secondary"):
    button = QPushButton(text)
    button.setObjectName(object_name)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


class StudioCard(QFrame):
    def __init__(self, icon, title, description, action_text, callback):
        super().__init__()
        self.setObjectName("StudioCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 15, 16, 15)
        layout.setSpacing(9)
        top = QHBoxLayout()
        top.addWidget(make_label(icon, "CardIcon"))
        top.addStretch()
        top.addWidget(make_label("↗", "Muted"))
        layout.addLayout(top)
        layout.addWidget(make_label(title, "CardTitle"))
        detail = make_label(description, "CardCopy")
        detail.setWordWrap(True)
        layout.addWidget(detail)
        layout.addStretch()
        action = make_button(action_text, "Secondary")
        action.clicked.connect(callback)
        layout.addWidget(action)


class HomePage(QWidget):
    def __init__(self, open_flowchart, open_mindmap, open_notes, open_research):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(30, 27, 30, 28)
        outer.setSpacing(18)

        greeting = QHBoxLayout()
        intro = QVBoxLayout()
        intro.setSpacing(5)
        intro.addWidget(make_label("YOUR CREATIVE WORKSPACE", "Eyebrow"))
        intro.addWidget(make_label("Good ideas need a place.", "HeroTitle"))
        intro.addWidget(make_label("Think clearly. Connect the dots. Turn plans into progress.", "HeroCopy"))
        greeting.addLayout(intro)
        greeting.addStretch()
        outer.addLayout(greeting)

        hero = QFrame()
        hero.setObjectName("Hero")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(23, 20, 23, 20)
        hero_layout.setSpacing(18)
        hero_text = QVBoxLayout()
        hero_text.setSpacing(8)
        hero_text.addWidget(make_label("START WITH A CLEAR PICTURE", "Eyebrow"))
        hero_text.addWidget(make_label("Map out your next big idea.", "HeroTitle"))
        copy = make_label("Build a flowchart, explore decisions, and make complex things easier to understand.")
        copy.setObjectName("HeroCopy")
        copy.setWordWrap(True)
        hero_text.addWidget(copy)
        actions = QHBoxLayout()
        start = make_button("Open Flowchart Studio  →", "Primary")
        start.clicked.connect(open_flowchart)
        actions.addWidget(start)
        actions.addWidget(make_label("LOCAL-FIRST  •  PRIVATE BY DESIGN", "HeroPill"))
        actions.addStretch()
        hero_text.addLayout(actions)
        hero_layout.addLayout(hero_text, 1)
        hero_art = QFrame()
        hero_art.setFixedWidth(190)
        hero_art.setStyleSheet("QFrame { background:#1a3555; border:1px solid #34577f; border-radius:14px; }")
        art_layout = QVBoxLayout(hero_art)
        art_layout.setContentsMargins(15, 13, 15, 13)
        art_layout.addWidget(make_label("IDEA", "Eyebrow"))
        art_layout.addWidget(make_label("◈", "HeroTitle"))
        art_layout.addWidget(make_label("↓", "HeroCopy"))
        art_layout.addWidget(make_label("PLAN  →  BUILD", "PanelTitle"))
        hero_layout.addWidget(hero_art)
        outer.addWidget(hero)

        section = QHBoxLayout()
        section.addWidget(make_label("Your studios", "PanelTitle"))
        section.addStretch()
        section.addWidget(make_label("CHOOSE A WORKSPACE", "Eyebrow"))
        outer.addLayout(section)

        cards = QGridLayout()
        cards.setHorizontalSpacing(12)
        cards.setVerticalSpacing(12)
        cards.addWidget(StudioCard("⌘", "Flowchart Studio", "Build visual processes with editable shapes and connectors.", "Open flowcharts  →", open_flowchart), 0, 0)
        cards.addWidget(StudioCard("✧", "Idea Vault", "Capture ideas, organize collections, and connect thoughts with mind maps.", "Open Idea Vault  →", open_mindmap), 0, 1)
        cards.addWidget(StudioCard("▤", "Notes Studio", "Write and organize rich-text notes stored locally.", "Open notes  →", open_notes), 1, 0)
        cards.addWidget(StudioCard("⌕", "Research Studio", "Collect sources, keep reference notes, and organize what you discover.", "Open research  →", open_research), 1, 1)
        outer.addLayout(cards)
        outer.addStretch(1)

        bottom = QHBoxLayout()
        bottom.addWidget(make_label("BUILT FOR FOCUS", "Eyebrow"))
        bottom.addStretch()
        bottom.addWidget(make_label("Your work stays on this device.", "Muted"))
        outer.addLayout(bottom)


class PlaceholderPage(QWidget):
    def __init__(self, title, description, symbol):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 32, 34, 32)
        layout.setSpacing(14)
        layout.addWidget(make_label("WORKSPACE", "Eyebrow"))
        layout.addWidget(make_label(title, "PageTitle"))
        detail = make_label(description, "Muted")
        detail.setWordWrap(True)
        layout.addWidget(detail)
        panel = QFrame()
        panel.setObjectName("PlaceholderHero")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(24, 24, 24, 24)
        panel_layout.addWidget(make_label(symbol, "HeroTitle"))
        panel_layout.addWidget(make_label("This studio is on the roadmap.", "PanelTitle"))
        panel_layout.addWidget(make_label("The workspace shell is ready. Its editing tools will be built here next.", "Muted"))
        panel_layout.addStretch()
        panel.setMinimumHeight(210)
        layout.addSpacing(10)
        layout.addWidget(panel)
        layout.addStretch()


class RecoveryCenter(QDialog):
    """Browse automatic local snapshots and restore a selected resource version."""

    def __init__(self, database, parent=None):
        super().__init__(parent)
        self.database = database
        self.recovery = RecoveryManager(database)
        self.setWindowTitle("Flowdesk Recovery Center")
        self.resize(760, 500)
        layout = QVBoxLayout(self)
        heading = QLabel("Recovery Center")
        heading.setObjectName("PageTitle")
        layout.addWidget(heading)
        hint = QLabel("Previous versions are captured automatically when a saved resource changes.")
        hint.setObjectName("Muted")
        layout.addWidget(hint)
        split = QSplitter(Qt.Orientation.Horizontal)
        self.snapshot_list = QListWidget()
        self.snapshot_list.currentRowChanged.connect(self.preview)
        split.addWidget(self.snapshot_list)
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        split.addWidget(self.preview_text)
        split.setSizes([290, 450])
        layout.addWidget(split, 1)
        actions = QHBoxLayout()
        self.status = QLabel("Select a previous version to preview it.")
        self.status.setObjectName("Muted")
        actions.addWidget(self.status, 1)
        restore = QPushButton("Restore selected version")
        restore.setObjectName("Primary")
        restore.clicked.connect(self.restore_selected)
        actions.addWidget(restore)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(self.refresh)
        actions.addWidget(refresh)
        layout.addLayout(actions)
        self.refresh()

    def refresh(self):
        self.snapshots = self.recovery.recent(200)
        self.snapshot_list.clear()
        for row in self.snapshots:
            label = f'{row["title"] or "Untitled"}  ·  {row["resource_type"]}  ·  {row["created_at"]}'
            self.snapshot_list.addItem(label)
        if self.snapshots:
            self.snapshot_list.setCurrentRow(0)
        else:
            self.preview_text.clear()
            self.status.setText("No recovery versions yet. They appear after a saved resource is edited.")

    def preview(self, index):
        if not 0 <= index < len(getattr(self, "snapshots", [])):
            self.preview_text.clear()
            return
        row = self.snapshots[index]
        self.preview_text.setPlainText(
            f'Title: {row["title"]}\nType: {row["resource_type"]}\n'
            f'Saved: {row["created_at"]}\n\n{row["content"]}'
        )
        self.status.setText(f'Previous version of resource {row["resource_id"]}')

    def restore_selected(self):
        index = self.snapshot_list.currentRow()
        if not 0 <= index < len(getattr(self, "snapshots", [])):
            return
        snapshot = self.snapshots[index]
        answer = QMessageBox.question(
            self,
            "Restore previous version?",
            "This will replace the current saved content with the selected version. "
            "The current version is preserved as another recovery snapshot.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        # The database update trigger preserves the current version automatically.
        restored = self.recovery.restore(snapshot["id"])
        if restored is None:
            QMessageBox.warning(self, "Restore unavailable", "This recovery version no longer exists.")
            self.refresh()
            return
        self.status.setText("Previous version restored. Reopen the resource to refresh its editor.")
        QMessageBox.information(self, "Version restored", "The saved resource has been restored.")


class MainWindow(QMainWindow):
    def __init__(self, database: Database, settings: SettingsManager | None = None):
        super().__init__()
        icon_path = Path(__file__).resolve().parent.parent / "assets" / "flowdesk.png"
        self.setWindowIcon(QIcon(str(icon_path)))
        self.database = database
        self.settings = settings or SettingsManager(self)
        self.setWindowTitle("Flowdesk")
        self.resize(
            self.settings.get("workspace.window_width", 1440),
            self.settings.get("workspace.window_height", 900),
        )
        self.setMinimumSize(1080, 700)
        self.setStyleSheet(STYLESHEET)

        root = QWidget()
        root.setObjectName("Root")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(252)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(18, 24, 18, 18)
        side.setSpacing(4)

        brand_row = QHBoxLayout()
        brand_row.addWidget(make_label("F", "BrandMark"))
        brand_text = QVBoxLayout()
        brand_text.setSpacing(1)
        brand_text.addWidget(make_label("Flowdesk", "Brand"))
        brand_text.addWidget(make_label("THINK. PLAN. BUILD.", "Tagline"))
        brand_row.addLayout(brand_text)
        brand_row.addStretch()
        side.addLayout(brand_row)
        side.addSpacing(26)
        side.addWidget(make_label("WORKSPACE", "SectionLabel"))

        self.pages = QStackedWidget()
        self.nav_buttons = []
        self.flowchart = FlowchartStudio(database)
        self.idea_vault = IdeaVaultStudio(database)
        self.notes = NotesEditor(database)
        self.research = ResearchEditor(database)
        self.settings_page = SettingsPage(self.settings, database)
        self.settings_page.advanced_mode_changed.connect(self._set_advanced_mode)
        self._add_nav("⌂", "Overview", side, self._make_home())
        self._add_nav("◇", "Flowchart Studio", side, self.flowchart)
        self._add_nav("✧", "Idea Vault", side, self.idea_vault)
        self._add_nav("▤", "Notes Studio", side, self.notes)
        self._add_nav("⌕", "Research Studio", side, self.research)
        self._add_nav("⚙", "Settings", side, self.settings_page)
        side.addStretch()

        footer = QFrame()
        footer.setObjectName("SidebarFooter")
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(12, 12, 12, 12)
        footer_layout.setSpacing(5)
        footer_layout.addWidget(make_label("✦  YOUR SPACE, YOUR RULES", "FooterTitle"))
        footer_layout.addWidget(make_label("Offline-friendly. Local-first. Yours.", "FooterText"))
        side.addWidget(footer)
        side.addSpacing(12)
        side.addWidget(make_label("TERNEL STUDIOS  ·  V1.1", "Tagline"))

        content = QWidget()
        content.setObjectName("Content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 22)
        content_layout.setSpacing(13)

        topbar = QFrame()
        topbar.setObjectName("Topbar")
        self.topbar = topbar
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(18, 12, 17, 12)
        self.page_label = make_label("Overview", "Breadcrumb")
        top_layout.addWidget(self.page_label)
        top_layout.addStretch()
        self.global_search = QLineEdit()
        self.global_search.setObjectName("GlobalSearch")
        self.global_search.setPlaceholderText("Search everything…")
        self.global_search.setClearButtonEnabled(True)
        self.global_search.setToolTip("Search notes, ideas, and research sources · Ctrl+K")
        self.global_search.textChanged.connect(self._search_resources)
        self.global_search.returnPressed.connect(self._open_first_search_result)
        top_layout.addWidget(self.global_search)
        self.recovery_button = make_button("Recovery", "IconButton")
        self.recovery_button.clicked.connect(self.open_recovery_center)
        top_layout.addWidget(self.recovery_button)
        self.mode_button = make_button("Standard Mode", "IconButton")
        self.mode_button.setCheckable(True)
        self.mode_button.toggled.connect(self._set_advanced_mode)
        top_layout.addWidget(self.mode_button)
        content_layout.addWidget(topbar)

        # A fresh, studio-aware tool strip. Its actions are rebuilt whenever
        # navigation changes, so each editor only exposes relevant commands.
        self.studio_toolbar = QToolBar("Studio Tools", self)
        self.studio_toolbar.setObjectName("StudioToolbar")
        self.studio_toolbar.setMovable(False)
        self.studio_toolbar.setFloatable(False)
        self.studio_toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.studio_toolbar.setMinimumHeight(48)
        content_layout.addWidget(self.studio_toolbar)
        content_layout.addWidget(self.pages, 1)

        self._page_opacity = QGraphicsOpacityEffect(self.pages)
        self._page_opacity.setOpacity(1.0)
        self.pages.setGraphicsEffect(self._page_opacity)
        self._page_fade = QPropertyAnimation(self._page_opacity, b"opacity", self)
        self._page_fade.setDuration(150)
        self._page_fade.setEasingCurve(QEasingCurve.Type.OutCubic)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(root)
        self._add_shortcuts()
        self.settings.settings_changed.connect(self._on_setting_changed)
        self._restore_start_page()

    def open_recovery_center(self):
        dialog = RecoveryCenter(self.database, self)
        dialog.exec()

    def _sync_mode_button(self):
        advanced = self.settings.get("mode") == "advanced"
        blocked = self.mode_button.blockSignals(True)
        self.mode_button.setChecked(advanced)
        self.mode_button.setText("Advanced Mode" if advanced else "Standard Mode")
        self.mode_button.blockSignals(blocked)
        for studio in (self.flowchart, self.idea_vault, self.notes, self.research):
            studio.set_advanced_mode(advanced)

    def _set_advanced_mode(self, enabled):
        self.settings.set("mode", "advanced" if enabled else "standard")
        self._sync_mode_button()

    def _on_setting_changed(self, key, value):
        if key in ("mode", "*"):
            self._sync_mode_button()

    def _restore_start_page(self):
        default_page = self.settings.get("general.default_studio", "overview")
        if self.settings.get("general.restore_last_session", True):
            page = self.settings.get("workspace.last_page", default_page)
        else:
            page = default_page
        indexes = {
            "overview": 0, "flowchart": 1, "mindmap": 2, "idea vault": 2,
            "notes": 3, "research": 4, "settings": 5,
        }
        self.navigate(indexes.get(page, 0))

    def closeEvent(self, event):
        page_keys = ["overview", "flowchart", "mindmap", "notes", "research", "settings"]
        index = self.pages.currentIndex()
        if 0 <= index < len(page_keys):
            self.settings.set("workspace.last_page", page_keys[index])
        self.settings.set("workspace.window_width", self.width())
        self.settings.set("workspace.window_height", self.height())
        self.settings.save()
        super().closeEvent(event)

    def _make_home(self):
        return HomePage(
            lambda: self.navigate(1),
            lambda: self.navigate(2),
            lambda: self.navigate(3),
            lambda: self.navigate(4),
        )

    def _add_nav(self, symbol, title, side_layout, page):
        index = self.pages.addWidget(page)
        button = QPushButton(f"{symbol}    {title}")
        button.setObjectName("NavButton")
        button.setCheckable(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
        side_layout.addWidget(button)
        self.nav_buttons.append(button)

    def _find_note(self):
        query, accepted = QInputDialog.getText(self, "Find in note", "Text to find:")
        if accepted and query and not self.notes.editor.find(query):
            cursor = self.notes.editor.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            self.notes.editor.setTextCursor(cursor)
            self.notes.editor.find(query)

    def _add_tool_action(self, text, callback, tooltip=None):
        action = QAction(text, self)
        action.setToolTip(tooltip or text)
        action.triggered.connect(lambda checked=False, fn=callback: fn())
        self.studio_toolbar.addAction(action)
        return action

    def _add_tool_separator(self):
        self.studio_toolbar.addSeparator()

    def _populate_studio_toolbar(self, index):
        self.studio_toolbar.clear()
        if index == 1:
            self._add_tool_action("Select", self.flowchart.select_tool, "Select and move diagram objects")
            self._add_tool_action(
                "Move", lambda: self.flowchart.view.setDragMode(
                    QGraphicsView.DragMode.ScrollHandDrag
                ), "Pan around the canvas"
            )
            self._add_tool_action("Connect", self.flowchart.toggle_connect, "Create a connector between shapes")
            self._add_tool_separator()
            self._add_tool_action("Process", self.flowchart.add_process)
            self._add_tool_action("Decision", self.flowchart.add_decision)
            self._add_tool_separator()
            self._add_tool_action("Undo", self.flowchart.undo)
            self._add_tool_action("Redo", self.flowchart.redo)
            self._add_tool_separator()
            self._add_tool_action("Zoom −", lambda: self.flowchart.view.scale(1 / 1.12, 1 / 1.12))
            self._add_tool_action("Zoom +", lambda: self.flowchart.view.scale(1.12, 1.12))
            self._add_tool_action("Fit", self.flowchart.fit_all)
            self._add_tool_action("Grid", self.flowchart.toggle_grid)
            self._add_tool_separator()
            self._add_tool_action("Open", self.flowchart.open_file)
            self._add_tool_action("Save", self.flowchart.save_file)
            self._add_tool_action("Export PNG", self.flowchart.export_png)
        elif index == 2:
            self._add_tool_action("New idea", self.idea_vault.new_idea)
            self._add_tool_action("Save idea", self.idea_vault.save_idea)
            self._add_tool_action("All ideas", lambda: self.idea_vault.navigate(1))
            self._add_tool_action("Collections", lambda: self.idea_vault.navigate(2))
            self._add_tool_action("Mind Maps", lambda: self.idea_vault.navigate(3))
        elif index == 3:
            self._add_tool_action("Bold", self.notes.bold)
            self._add_tool_action("Italic", self.notes.italic)
            self._add_tool_action("Underline", self.notes.underline)
            self._add_tool_separator()
            self._add_tool_action("Heading 1", lambda: self.notes.set_heading(1))
            self._add_tool_action("Heading 2", lambda: self.notes.set_heading(2))
            self._add_tool_action("Bullets", self.notes.bullets)
            self._add_tool_separator()
            self._add_tool_action("Find", self._find_note)
            self._add_tool_action("New note", self.notes.new)
            self._add_tool_action("Save note", self.notes.save)
        elif index == 4:
            self._add_tool_action("New source", self.research.new)
            self._add_tool_action("Open link", self.research.open_url)
            self._add_tool_action("Save source", self.research.save)

        self.studio_toolbar.setVisible(1 <= index <= 4)

    def navigate(self, index):
        self._animate_page_change(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        self.page_label.setText(self.nav_buttons[index].text().split("    ", 1)[-1])
        # Each Studio gets its own restrained identity inside the shared V2 shell.
        accents = {
            0: "#75aaff", 1: "#65a9ff", 2: "#b69aff",
            3: "#70d6c3", 4: "#e8b875", 5: "#91a8c7",
        }
        accent = accents.get(index, "#75aaff")
        self.page_label.setStyleSheet(f"color: {accent}; font-weight: 800;")
        self.topbar.setStyleSheet(
            f"QFrame#Topbar {{ border-top: 2px solid {accent}; }}"
        )
        self._populate_studio_toolbar(index)

    def _search_resources(self, query):
        """Search all saved resource types and show a compact result menu."""
        query = query.strip()
        if not query:
            if hasattr(self, "_search_menu"):
                self._search_menu.hide()
            return
        with self.database.connect() as connection:
            rows = connection.execute(
                """SELECT id, resource_type, title, updated_at
                   FROM resources
                   WHERE title LIKE ? OR content LIKE ?
                   ORDER BY updated_at DESC LIMIT 12""",
                (f"%{query}%", f"%{query}%"),
            ).fetchall()
        menu = getattr(self, "_search_menu", None)
        if menu is None:
            menu = QMenu(self)
            self._search_menu = menu
        menu.clear()
        self._search_results = list(rows)
        labels = {
            "note": "Notes",
            "idea": "Idea Vault",
            "research-source": "Research",
            "flowchart": "Flowchart",
            "mindmap": "Idea Vault",
        }
        for index, row in enumerate(rows):
            studio = labels.get(row["resource_type"], row["resource_type"].replace("-", " ").title())
            action = menu.addAction(f'{row["title"]}    ·    {studio}')
            action.triggered.connect(
                lambda checked=False, i=index: self._open_search_result(i)
            )
        if not rows:
            empty = menu.addAction("No matching resources")
            empty.setEnabled(False)
        menu.popup(self.global_search.mapToGlobal(
            self.global_search.rect().bottomLeft()
        ))

    def _open_first_search_result(self):
        if getattr(self, "_search_results", None):
            self._open_search_result(0)

    def _open_search_result(self, index):
        rows = getattr(self, "_search_results", [])
        if not 0 <= index < len(rows):
            return
        row = rows[index]
        kind = row["resource_type"]
        if kind == "note":
            self.navigate(3)
            self.notes.resource_id = row["id"]
            self.notes.title.setText(row["title"])
            self.notes.editor.setHtml(row["content"])
            self.notes.status.setText("Opened from global search")
        elif kind == "research-source":
            self.navigate(4)
            self.research.refresh(selected_id=row["id"])
        elif kind == "idea":
            self.navigate(2)
            self.idea_vault.navigate(1)
            match = next(
                (i for i, item in enumerate(self.idea_vault._ideas)
                 if item["id"] == row["id"]),
                -1,
            )
            if match >= 0:
                self.idea_vault.idea_list.setCurrentRow(match)
        elif kind in ("flowchart", "mindmap"):
            self.navigate(1 if kind == "flowchart" else 2)
        self.global_search.clear()
        if hasattr(self, "_search_menu"):
            self._search_menu.hide()

    def _animate_page_change(self, index):
        if self.pages.currentIndex() == index:
            return
        self._page_fade.stop()
        self._page_opacity.setOpacity(0.88)
        self.pages.setCurrentIndex(index)
        self._page_fade.setStartValue(0.88)
        self._page_fade.setEndValue(1.0)
        self._page_fade.start()

    def _add_shortcuts(self):
        search_action = QAction(self)
        search_action.setShortcut(QKeySequence("Ctrl+K"))
        search_action.triggered.connect(self.global_search.setFocus)
        self.addAction(search_action)
        delete_action = QAction(self)
        delete_action.setShortcut(QKeySequence.StandardKey.Delete)
        delete_action.triggered.connect(self.flowchart.delete_selected)
        self.addAction(delete_action)
        escape_action = QAction(self)
        escape_action.setShortcut(QKeySequence(Qt.Key.Key_Escape))
        escape_action.triggered.connect(self.flowchart.scene.clearSelection)
        self.addAction(escape_action)
