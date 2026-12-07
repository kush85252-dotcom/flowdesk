"""Modern workspace shell styling for Flowdesk.

This layer refines the existing Qt Widgets shell without replacing Studio
widgets or changing their behavior. Editing surfaces remain opaque for clarity.
"""
from __future__ import annotations


def build_modern_shell_stylesheet() -> str:
    return """
    /* Window surfaces */
    QMainWindow, QWidget#Root, QWidget#Content {
        background: #101722;
    }
    QFrame#Sidebar {
        background: #151f2d;
        border-right: 1px solid #29384b;
    }
    QFrame#Topbar {
        background: #192535;
        border: 1px solid #2b3b50;
        border-radius: 15px;
    }
    QFrame#SidebarFooter {
        background: #1b2b40;
        border: 1px solid #304966;
        border-radius: 13px;
    }

    /* Brand and navigation */
    QLabel#BrandMark {
        background: #397bd8;
        border-radius: 12px;
        min-width: 40px; max-width: 40px;
        min-height: 40px; max-height: 40px;
        font-size: 19px; font-weight: 800;
    }
    QLabel#Brand { font-size: 19px; font-weight: 750; }
    QLabel#Tagline { color: #8195ad; font-size: 8px; letter-spacing: 1.6px; }
    QLabel#SectionLabel {
        color: #8297b1; font-size: 9px; font-weight: 800;
        padding: 13px 10px 7px; letter-spacing: 1.5px;
    }
    QPushButton#NavButton {
        background: transparent;
        color: #b7c5d7;
        border: 1px solid transparent;
        border-radius: 10px;
        padding: 11px 12px;
        text-align: left;
        font-size: 12px;
        font-weight: 600;
    }
    QPushButton#NavButton:hover {
        background: #202f43;
        color: #f1f6ff;
    }
    QPushButton#NavButton:checked {
        background: #233e60;
        color: #a9ccff;
        border: 1px solid #34577f;
    }

    /* Command bar */
    QLabel#Breadcrumb {
        color: #edf3fc;
        font-size: 13px;
        font-weight: 700;
    }
    QLineEdit#Search {
        background: #111c2a;
        border: 1px solid #33465f;
        border-radius: 10px;
        color: #edf3fc;
        padding: 10px 13px;
        font-size: 11px;
        min-height: 18px;
    }
    QLineEdit#Search:focus { border: 1px solid #6b9fff; }
    QPushButton#IconButton {
        background: #233248;
        border: 1px solid #354b67;
        border-radius: 10px;
        color: #d4e0f0;
        padding: 9px 12px;
        font-size: 11px;
        font-weight: 650;
    }
    QPushButton#IconButton:hover {
        background: #2c4260;
        border-color: #5479a7;
        color: #ffffff;
    }

    /* Overview and workspace cards */
    QLabel#Eyebrow {
        color: #83b2ff;
        font-size: 9px;
        font-weight: 800;
        letter-spacing: 1.7px;
    }
    QLabel#HeroTitle {
        color: #f4f7fc;
        font-size: 27px;
        font-weight: 750;
    }
    QLabel#HeroCopy, QLabel#Muted, QLabel#PanelHint, QLabel#CardCopy {
        color: #aabbd0;
    }
    QFrame#Hero {
        background: #1a2c42;
        border: 1px solid #314d70;
        border-radius: 18px;
    }
    QFrame#Panel, QFrame#StudioCard {
        background: #182434;
        border: 1px solid #2b3c52;
        border-radius: 15px;
    }
    QFrame#StudioCard:hover {
        background: #1d2d42;
        border: 1px solid #527cad;
    }
    QLabel#CardIcon {
        background: #263f5e;
        color: #a9ccff;
        border-radius: 11px;
        min-width: 38px; max-width: 38px;
        min-height: 38px; max-height: 38px;
    }
    QLabel#CardTitle, QLabel#PanelTitle {
        color: #edf3fc;
        font-size: 13px;
        font-weight: 700;
    }
    QPushButton#Primary {
        background: #397bd8;
        border: 1px solid #5795ed;
        border-radius: 10px;
        color: #ffffff;
        padding: 10px 15px;
        font-size: 11px;
        font-weight: 700;
    }
    QPushButton#Primary:hover { background: #4c8de8; }
    QPushButton#Secondary {
        background: #223248;
        border: 1px solid #354b67;
        border-radius: 10px;
        color: #e0eaf7;
        padding: 9px 13px;
        font-size: 11px;
        font-weight: 650;
    }
    QPushButton#Secondary:hover {
        background: #2b4260;
        border-color: #5479a7;
    }

    /* Keep editing surfaces calm and readable */
    QTextEdit#RichTextEditor, QPlainTextEdit#PseudocodeEditor,
    QGraphicsView#MindMapCanvas {
        background: #101925;
        border: 1px solid #2b3b50;
        border-radius: 12px;
    }
    QToolTip {
        background: #23364e;
        color: #f3f7fd;
        border: 1px solid #4b6688;
        padding: 6px 8px;
    }
    QScrollBar:vertical { background: transparent; width: 9px; margin: 3px; }
    QScrollBar::handle:vertical {
        background: #405773; min-height: 28px; border-radius: 4px;
    }
    QScrollBar::handle:vertical:hover { background: #6485ad; }
    """


