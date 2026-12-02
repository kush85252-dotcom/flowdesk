"""Main Flowdesk window and studio navigation."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QMainWindow,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget)
from flowdesk.database import Database
from flowdesk.studios.flowchart import FlowchartStudio

STYLESHEET = """
QMainWindow, QWidget { background:#111823; color:#e8eef7; }
QFrame#Sidebar { background:#172231; border-right:1px solid #29384b; }
QLabel#Brand { color:#f4f7fc; font-size:22px; font-weight:700; }
QLabel#Tagline, QLabel#Muted { color:#93a5bb; font-size:11px; }
QLabel#PageTitle { color:#f4f7fc; font-size:23px; font-weight:650; }
QPushButton { background:transparent; color:#c6d2e1; border:0; border-radius:7px; padding:10px; text-align:left; }
QPushButton:hover { background:#26364a; color:white; }
QPushButton:checked { background:#29476d; color:white; }
QPushButton#Primary { background:#3978c8; color:white; font-weight:600; padding:9px 13px; }
QFrame#Toolbar { background:#172231; border:1px solid #29384b; border-radius:10px; }
QLabel#WelcomeCard { background:#1b2a3c; border:1px solid #30445e; border-radius:12px; padding:22px; }
"""

class PlaceholderPage(QWidget):
    def __init__(self, title, description):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        heading = QLabel(title)
        heading.setObjectName("PageTitle")
        detail = QLabel(description)
        detail.setObjectName("Muted")
        detail.setWordWrap(True)
        layout.addWidget(heading)
        layout.addWidget(detail)
        layout.addStretch()

class HomePage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        title = QLabel("Your workspace")
        title.setObjectName("PageTitle")
        intro = QLabel("A calm place to think, plan, and build.")
        intro.setObjectName("Muted")
        card = QLabel("Welcome to Flowdesk\n\nStart with a flowchart, collect notes, or organize research. Your workspace is designed to stay local and under your control.")
        card.setObjectName("WelcomeCard")
        card.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(intro)
        layout.addSpacing(20)
        layout.addWidget(card)
        layout.addStretch()

class MainWindow(QMainWindow):
    def __init__(self, database: Database):
        super().__init__()
        self.database = database
        self.setWindowTitle("Flowdesk")
        self.resize(1180, 760)
        self.setMinimumSize(900, 600)
        self.setStyleSheet(STYLESHEET)

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 24, 16, 18)
        brand = QLabel("Flowdesk")
        brand.setObjectName("Brand")
        tagline = QLabel("THINK. PLAN. BUILD.")
        tagline.setObjectName("Tagline")
        side_layout.addWidget(brand)
        side_layout.addWidget(tagline)
        side_layout.addSpacing(24)

        self.pages = QStackedWidget()
        self.nav_buttons = []
        self.flowchart = FlowchartStudio()
        self._add_page("Home", HomePage(), side_layout)
        self._add_page("Flowchart Studio", self.flowchart, side_layout)
        self._add_page("Notes Studio", PlaceholderPage("Notes Studio", "Markdown notes and notebook organization are planned."), side_layout)
        self._add_page("Research Center", PlaceholderPage("Research Center", "Organize sources, findings, and observations."), side_layout)
        self._add_page("Pseudocode Studio", PlaceholderPage("Pseudocode Studio", "Draft structured algorithms in plain language."), side_layout)
        self._add_page("Code & Text Editor", PlaceholderPage("Code & Text Editor", "A focused space for code snippets and text."), side_layout)
        side_layout.addStretch()
        version = QLabel("VERSION 0.1.0")
        version.setObjectName("Tagline")
        side_layout.addWidget(version)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(22, 18, 22, 18)
        toolbar = QFrame()
        toolbar.setObjectName("Toolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        self.page_label = QLabel("Home")
        self.page_label.setObjectName("PageTitle")
        toolbar_layout.addWidget(self.page_label)
        toolbar_layout.addStretch()
        self.add_process_button = QPushButton("+ Process")
        self.add_process_button.setObjectName("Primary")
        self.add_process_button.clicked.connect(self.flowchart.add_process)
        self.add_decision_button = QPushButton("+ Decision")
        self.add_decision_button.setObjectName("Primary")
        self.add_decision_button.clicked.connect(self.flowchart.add_decision)
        self.delete_button = QPushButton("Delete selected")
        self.delete_button.clicked.connect(self.flowchart.delete_selected)
        for button in (self.add_process_button, self.add_decision_button, self.delete_button):
            toolbar_layout.addWidget(button)
        content_layout.addWidget(toolbar)
        content_layout.addWidget(self.pages, 1)
        root_layout.addWidget(sidebar)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(root)
        self._add_shortcuts()
        self.navigate(0)

    def _add_page(self, title, page, side_layout):
        index = self.pages.addWidget(page)
        button = QPushButton(title)
        button.setCheckable(True)
        button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
        side_layout.addWidget(button)
        self.nav_buttons.append(button)

    def navigate(self, index):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        self.page_label.setText(self.nav_buttons[index].text())
        visible = index == 1
        self.add_process_button.setVisible(visible)
        self.add_decision_button.setVisible(visible)
        self.delete_button.setVisible(visible)

    def _add_shortcuts(self):
        delete_action = QAction(self)
        delete_action.setShortcut(QKeySequence.StandardKey.Delete)
        delete_action.triggered.connect(self.flowchart.delete_selected)
        self.addAction(delete_action)
        escape_action = QAction(self)
        escape_action.setShortcut(QKeySequence(Qt.Key.Key_Escape))
        escape_action.triggered.connect(self.flowchart.scene.clearSelection)
        self.addAction(escape_action)
