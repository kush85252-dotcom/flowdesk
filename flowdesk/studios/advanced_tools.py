"""Advanced tool panels for Flowdesk's four active Studios."""
import re
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QInputDialog,
)


def _button(text, callback):
    button = QPushButton(text)
    button.setObjectName("Secondary")
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(callback)
    return button


def create_advanced_panel(kind, studio):
    panel = QFrame()
    panel.setObjectName("AdvancedTools")
    panel.setStyleSheet(
        "QFrame#AdvancedTools { background:#101d2d; border:1px solid #26384f; border-radius:9px; }"
    )
    row = QHBoxLayout(panel)
    row.setContentsMargins(12, 7, 12, 7)
    row.setSpacing(7)
    heading = QLabel("ADVANCED")
    heading.setStyleSheet("font-size:9px;font-weight:800;letter-spacing:1px;color:#83a9d8;")
    row.addWidget(heading)

    if kind == "flowchart":
        row.addWidget(_button("Duplicate selection", studio.duplicate_selected))
        row.addWidget(_button("Fit canvas", studio.fit_all))
        row.addWidget(_button("Toggle grid", studio.toggle_grid))
        count = QLabel("Select shapes to work with multiple items")
        row.addStretch(1)
        row.addWidget(count)
        studio.selection_count_label = count
        studio.scene.selectionChanged.connect(studio.update_selection_count)
    elif kind == "mindmap":
        row.addWidget(_button("Find node", studio.find_node))
        row.addWidget(_button("Expand all branches", studio.expand_all))
        row.addWidget(_button("Collapse selected", studio.collapse_selected))
        row.addWidget(_button("Rearrange map", studio.apply_layout))
        row.addWidget(_button("Fit canvas", studio.fit_all))
        row.addStretch(1)
        row.addWidget(QLabel("Navigation and layout tools"))
    elif kind == "notes":
        stats = QLabel()
        stats.setMinimumWidth(180)

        def update_stats():
            text = studio.editor.toPlainText()
            words = len(re.findall(r"\b\w+\b", text))
            stats.setText(f"{words} words  ·  {len(text)} characters")

        def find_text():
            query, ok = QInputDialog.getText(studio, "Find in note", "Text to find:")
            if ok and query and not studio.editor.find(query):
                QMessageBox.information(studio, "Find", "No further matches were found.")

        def export_markdown():
            path, _ = QFileDialog.getSaveFileName(
                studio, "Export note as Markdown", "", "Markdown (*.md)"
            )
            if path:
                try:
                    Path(path).write_text(
                        studio.editor.document().toMarkdown(), encoding="utf-8"
                    )
                except OSError as error:
                    QMessageBox.warning(studio, "Export failed", str(error))
                else:
                    studio.status.setText("Exported Markdown · " + Path(path).name)

        studio.editor.textChanged.connect(update_stats)
        update_stats()
        row.addWidget(stats)
        row.addWidget(_button("Find in note", find_text))
        row.addWidget(_button("Export Markdown", export_markdown))
        row.addStretch(1)
        row.addWidget(QLabel("Live document tools"))

    return panel
