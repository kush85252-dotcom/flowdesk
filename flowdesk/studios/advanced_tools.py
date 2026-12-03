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
        studio.scene.selectionChanged.connect(
            lambda: count.setText(f"{len(studio.scene.selectedItems())} selected item(s)")
        )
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
    elif kind == "pseudocode":
        indent = QComboBox()
        indent.addItems(["2 spaces", "4 spaces", "8 spaces"])

        def set_indent(value):
            width = int(value.split()[0])
            studio.editor.setTabStopDistance(
                studio.editor.fontMetrics().horizontalAdvance(" ") * width
            )

        indent.currentTextChanged.connect(set_indent)

        def normalize():
            lines = studio.editor.toPlainText().splitlines()
            studio.editor.setPlainText(
                "\n".join(line.expandtabs(4).rstrip() for line in lines)
            )
            studio.status.setText("Whitespace normalized")

        def check_structure():
            pairs = {
                "IF": "END IF", "FOR": "END FOR", "WHILE": "END WHILE",
                "FUNCTION": "END FUNCTION", "PROCEDURE": "END PROCEDURE",
                "REPEAT": "UNTIL",
            }
            stack, issues = [], []
            for number, raw in enumerate(studio.editor.toPlainText().splitlines(), 1):
                line = raw.strip().upper()
                if not line or line.startswith("//"):
                    continue
                if line.startswith("END "):
                    if not stack or stack[-1][1] != line:
                        issues.append(f"Line {number}: unexpected {line}")
                    else:
                        stack.pop()
                elif line.startswith("UNTIL "):
                    if not stack or stack[-1][1] != "UNTIL":
                        issues.append(f"Line {number}: UNTIL without matching REPEAT")
                    else:
                        stack.pop()
                else:
                    match = re.match(
                        r"^(IF|FOR|WHILE|FUNCTION|PROCEDURE|REPEAT)\b", line
                    )
                    if match:
                        stack.append((number, pairs[match.group(1)]))
            issues.extend(f"Line {line}: missing {ending}" for line, ending in stack)
            if issues:
                QMessageBox.warning(
                    studio, "Structure check", "\n".join(issues[:20])
                )
            else:
                QMessageBox.information(
                    studio, "Structure check",
                    "No unmatched control blocks found. This is a structural check, not a full parser.",
                )

        row.addWidget(QLabel("Indent"))
        row.addWidget(indent)
        row.addWidget(_button("Normalize whitespace", normalize))
        row.addWidget(_button("Check block structure", check_structure))
        row.addStretch(1)
        row.addWidget(QLabel("Offline diagnostics"))
    return panel
