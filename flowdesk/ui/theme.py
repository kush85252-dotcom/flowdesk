"""Shared Flowdesk visual tokens and Qt Widgets theme rules.

The stylesheet deliberately keeps editing surfaces opaque. Native window
materials are handled separately by platform adapters in a later layer.
"""
from __future__ import annotations

from PySide6.QtGui import QGuiApplication, QPalette

DARK = {
    "window": "#11151d",
    "surface": "#171e29",
    "surface_raised": "#202a38",
    "surface_input": "#101722",
    "border": "#2b3748",
    "border_strong": "#3a4b62",
    "text": "#edf2f8",
    "text_muted": "#a8b5c6",
    "accent": "#6b9fff",
    "accent_hover": "#82adff",
    "accent_surface": "#203653",
    "selection": "#29486e",
}

LIGHT = {
    "window": "#e9edf3",
    "surface": "#f2f5f9",
    "surface_raised": "#ffffff",
    "surface_input": "#e6ebf2",
    "border": "#d2dae5",
    "border_strong": "#b9c6d6",
    "text": "#1b2635",
    "text_muted": "#5d6c80",
    "accent": "#2869c7",
    "accent_hover": "#1f5cad",
    "accent_surface": "#dce9fb",
    "selection": "#c8dcf7",
}

TOKENS = {
    "radius_control": 8,
    "radius_panel": 12,
    "radius_window": 16,
    "space_1": 4,
    "space_2": 8,
    "space_3": 12,
    "space_4": 16,
    "space_5": 20,
    "space_6": 24,
}


def resolve_theme(choice: str) -> str:
    """Resolve the requested theme to a concrete palette."""
    if choice == "light":
        return "light"
    if choice == "dark":
        return "dark"
    app = QGuiApplication.instance()
    if app is not None:
        window_color = app.palette().color(QPalette.ColorRole.Window)
        return "light" if window_color.lightness() >= 128 else "dark"
    return "dark"


def build_stylesheet(choice: str = "dark") -> str:
    """Return shared theme overrides for the existing widget object names."""
    colors = LIGHT if resolve_theme(choice) == "light" else DARK
    c = colors
    return f"""
    QMainWindow, QWidget#Root, QWidget#Content, QWidget#SettingsPage {{
        background: {c["window"]}; color: {c["text"]};
    }}
    QWidget {{ color: {c["text"]}; }}
    QFrame#Sidebar {{
        background: {c["surface"]};
        border-right: 1px solid {c["border"]};
    }}
    QFrame#Topbar {{
        background: {c["surface"]};
        border: 1px solid {c["border"]};
        border-radius: 12px;
    }}
    QFrame#Hero, QFrame#PlaceholderHero {{
        background: {c["surface_raised"]};
        border: 1px solid {c["border_strong"]};
        border-radius: 16px;
    }}
    QFrame#Panel, QFrame#StudioCard {{
        background: {c["surface"]};
        border: 1px solid {c["border"]};
        border-radius: 12px;
    }}
    QFrame#StudioCard:hover {{
        background: {c["surface_raised"]};
        border: 1px solid {c["accent"]};
    }}
    QLabel#Brand, QLabel#HeroTitle, QLabel#PageTitle,
    QLabel#PanelTitle, QLabel#CardTitle, QLabel#SettingsTitle,
    QLabel#SettingsFieldLabel, QLabel#FooterTitle {{
        color: {c["text"]};
    }}
    QLabel#Muted, QLabel#HeroCopy, QLabel#PanelHint,
    QLabel#CardCopy, QLabel#FooterText, QLabel#SettingsHint,
    QLabel#SettingsPath, QLabel#Breadcrumb {{
        color: {c["text_muted"]};
    }}
    QLabel#Eyebrow {{ color: {c["accent"]}; }}
    QLabel#BrandMark, QLabel#CardIcon {{
        background: {c["accent_surface"]};
        color: {c["accent"]};
        border-radius: 10px;
    }}
    QPushButton#NavButton {{
        background: transparent;
        color: {c["text_muted"]};
        border: 1px solid transparent;
        border-radius: 9px;
        padding: 10px 12px;
        text-align: left;
    }}
    QPushButton#NavButton:hover {{
        background: {c["surface_raised"]};
        color: {c["text"]};
    }}
    QPushButton#NavButton:checked {{
        background: {c["accent_surface"]};
        color: {c["accent"]};
        border: 1px solid {c["border_strong"]};
    }}
    QPushButton#Primary {{
        background: {c["accent"]};
        color: #ffffff;
        border: 1px solid {c["accent"]};
        border-radius: 9px;
        padding: 9px 14px;
        font-weight: 700;
    }}
    QPushButton#Primary:hover {{ background: {c["accent_hover"]}; }}
    QPushButton#Secondary, QPushButton#IconButton {{
        background: {c["surface_raised"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        border-radius: 9px;
        padding: 8px 12px;
    }}
    QPushButton#Secondary:hover, QPushButton#IconButton:hover {{
        border-color: {c["accent"]};
        background: {c["accent_surface"]};
    }}
    QLineEdit, QTextEdit, QPlainTextEdit, QListWidget, QComboBox {{
        background: {c["surface_input"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        border-radius: 8px;
        selection-background-color: {c["selection"]};
        selection-color: {c["text"]};
        padding: 8px 10px;
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
    QListWidget:focus, QComboBox:focus {{
        border: 1px solid {c["accent"]};
    }}
    QMenu {{
        background: {c["surface_raised"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        padding: 5px;
    }}
    QMenu::item {{ padding: 7px 24px; border-radius: 5px; }}
    QMenu::item:selected {{
        background: {c["accent_surface"]};
        color: {c["text"]};
    }}
    QToolTip {{
        background: {c["surface_raised"]};
        color: {c["text"]};
        border: 1px solid {c["border_strong"]};
        padding: 5px 7px;
    }}
    QSplitter::handle {{ background: {c["window"]}; width: 5px; }}
    QSplitter::handle:hover {{ background: {c["accent"]}; }}
    QCheckBox, QRadioButton {{ color: {c["text"]}; spacing: 8px; }}
    """
