"""Mind Map Studio: editable hierarchical maps with local persistence."""
from __future__ import annotations

import json
import math
import uuid
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QBrush, QFont, QImage, QPainter, QPainterPath, QPen
from flowdesk.studios.advanced_tools import create_advanced_panel

from PySide6.QtWidgets import (
    QColorDialog, QFileDialog, QFrame, QGraphicsObject, QGraphicsPathItem,
    QGraphicsScene, QGraphicsView, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QMessageBox, QPushButton, QSplitter, QTextEdit, QVBoxLayout, QWidget,
    QComboBox,
)


BG = QColor("#0c1421")
PANEL = "#111e2e"
TEXT = "#e8f0fb"
MUTED = "#8fa2bb"
ACCENT = "#68a5ff"


class MindMapNode(QGraphicsObject):
    """A movable, selectable idea card."""

    def __init__(self, studio, record):
        super().__init__()
        self.studio = studio
        self.node_id = str(record["id"])
        self.text = str(record.get("text", "Idea"))
        self.details = str(record.get("details", ""))
        self.fill = str(record.get("color", "#1d3554"))
        self.parent_id = record.get("parent_id")
        self.collapsed = bool(record.get("collapsed", False))
        self.edges = []
        self._bounds = QRectF(0, 0, 198, 72)
        self.setFlags(
            QGraphicsObject.GraphicsItemFlag.ItemIsMovable
            | QGraphicsObject.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsObject.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setCacheMode(QGraphicsObject.CacheMode.DeviceCoordinateCache)
        self.setZValue(2)
        self.setPos(float(record.get("x", 0)), float(record.get("y", 0)))

    def boundingRect(self):
        return self._bounds.adjusted(-3, -3, 3, 3)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self._bounds
        selected = self.isSelected()
        fill = QColor(self.fill)
        if not fill.isValid():
            fill = QColor("#1d3554")
        painter.setBrush(QBrush(fill))
        border = QColor(ACCENT if selected else "#416386")
        painter.setPen(QPen(border, 2.2 if selected else 1.2))
        painter.drawRoundedRect(rect, 12, 12)

        painter.setPen(QPen(QColor(TEXT)))
        font = QFont("Segoe UI", 10)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(
            rect.adjusted(12, 8, -12, -8),
            Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
            self.text,
        )
        if self.collapsed:
            painter.setPen(QPen(QColor("#a9caff")))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(
                QRectF(rect.left() + 5, rect.bottom() - 18, rect.width() - 10, 12),
                Qt.AlignmentFlag.AlignRight,
                "collapsed",
            )

    def itemChange(self, change, value):
        if change == QGraphicsObject.GraphicsItemChange.ItemPositionHasChanged:
            for edge in tuple(self.edges):
                edge.update_path()
            if not self.studio._laying_out and not self.studio._restoring:
                self.studio._schedule_autosave()
        return super().itemChange(change, value)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if not self.studio._laying_out and not self.studio._restoring:
            self.studio._document_changed("Node moved", record_history=True)

    def mouseDoubleClickEvent(self, event):
        self.studio.edit_node(self)
        event.accept()


class MindMapEdge(QGraphicsPathItem):
    """A curved relationship line between two mind-map nodes."""

    def __init__(self, source, target, related=False):
        super().__init__()
        self.source = source
        self.target = target
        self.related = related
        self.setZValue(-1)
        pen = QPen(QColor("#6e94bb" if not related else "#b28be8"), 2.0 if not related else 1.6)
        if related:
            pen.setStyle(Qt.PenStyle.DashLine)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self.setPen(pen)
        source.edges.append(self)
        target.edges.append(self)
        self.update_path()

    def update_path(self):
        a = self.source.sceneBoundingRect().center()
        b = self.target.sceneBoundingRect().center()
        path = QPainterPath(a)
        middle = (a.x() + b.x()) / 2
        path.cubicTo(QPointF(middle, a.y()), QPointF(middle, b.y()), b)
        self.setPath(path)


class MindMapView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        self.setObjectName("MindMapCanvas")
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self.setBackgroundBrush(QBrush(BG))
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.BoundingRectViewportUpdate)

    def wheelEvent(self, event):
        factor = 1.12 if event.angleDelta().y() > 0 else 1 / 1.12
        self.scale(factor, factor)


class MindMapStudio(QWidget):
    """A practical local mind-map editor backed by Flowdesk's resources table."""

    def __init__(self, database):
        super().__init__()
        self.db = database
        self.document_id = None
        self.nodes = {}
        self.relations = []
        self._edge_items = []
        self._laying_out = False
        self._restoring = False
        self._loading_library = False
        self._history = []
        self._history_index = -1

        self._autosave = QTimer(self)
        self._autosave.setSingleShot(True)
        self._autosave.setInterval(900)
        self._autosave.timeout.connect(self.save_document)

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 24)
        root.setSpacing(12)

        header = QHBoxLayout()
        intro = QVBoxLayout()
        title = QLabel("Mind Map Studio")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Explore ideas, build branches, and connect related thoughts.")
        subtitle.setObjectName("Muted")
        intro.addWidget(title)
        intro.addWidget(subtitle)
        header.addLayout(intro, 1)
        self.document_title = QLineEdit("Untitled mind map")
        self.document_title.setPlaceholderText("Mind map name")
        self.document_title.setMinimumWidth(210)
        self.document_title.textChanged.connect(self._schedule_autosave)
        header.addWidget(self.document_title)
        root.addLayout(header)

        edit_toolbar = QHBoxLayout()
        edit_toolbar.setSpacing(7)
        for text, callback in (
            ("＋ Root", self.add_root),
            ("＋ Child", self.add_child),
            ("＋ Sibling", self.add_sibling),
            ("Link selected", self.link_selected),
            ("Delete", self.delete_selected),
            ("Collapse", self.collapse_selected),
            ("Expand all", self.expand_all),
        ):
            edit_toolbar.addWidget(self._button(text, callback, text == "＋ Child"))
        edit_toolbar.addStretch()

        view_toolbar = QHBoxLayout()
        view_toolbar.setSpacing(7)
        self.layout_combo = QComboBox()
        self.layout_combo.setMinimumWidth(165)
        self.layout_combo.addItems(["Horizontal tree", "Vertical tree"])
        self.layout_combo.currentIndexChanged.connect(self.apply_layout)
        view_toolbar.addWidget(self.layout_combo)
        view_toolbar.addStretch()
        view_toolbar.addWidget(self._button("Undo", self.undo))
        view_toolbar.addWidget(self._button("Redo", self.redo))
        view_toolbar.addWidget(self._button("Fit canvas", self.fit_all))
        view_toolbar.addWidget(self._button("Export PNG", self.export_png))
        view_toolbar.addWidget(self._button("Save map", self.save_document, True))
        root.addLayout(edit_toolbar)
        root.addLayout(view_toolbar)
        self.advanced_panel = create_advanced_panel('mindmap', self)
        root.addWidget(self.advanced_panel)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        library = QFrame()
        library.setObjectName("Panel")
        library.setMinimumWidth(155)
        library.setMaximumWidth(220)
        library_layout = QVBoxLayout(library)
        library_layout.setContentsMargins(12, 12, 12, 12)
        library_layout.setSpacing(8)
        library_layout.addWidget(self._label("YOUR MAPS", "PanelTitle"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Find a node…")
        self.search.returnPressed.connect(self.find_node)
        library_layout.addWidget(self.search)
        self.document_list = QListWidget()
        self.document_list.currentRowChanged.connect(self._open_library_row)
        library_layout.addWidget(self.document_list, 1)
        library_actions = QHBoxLayout()
        library_actions.addWidget(self._button("New", self.new_document))
        library_actions.addWidget(self._button("Delete map", self.delete_document))
        library_layout.addLayout(library_actions)

        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(5)
        self.hint = self._label(
            "SELECT A NODE  •  ADD CHILDREN OR SIBLINGS  •  DRAG TO ARRANGE  •  DOUBLE-CLICK TO RENAME",
            "Muted",
        )
        center_layout.addWidget(self.hint)
        self.scene = QGraphicsScene(self)
        self.scene.setSceneRect(-3000, -3000, 6000, 6000)
        self.view = MindMapView(self.scene)
        self.view.setFrameShape(QFrame.Shape.NoFrame)
        self.scene.selectionChanged.connect(self._selection_changed)
        center_layout.addWidget(self.view, 1)

        inspector = QFrame()
        inspector.setObjectName("Panel")
        inspector.setMinimumWidth(185)
        inspector.setMaximumWidth(250)
        inspector_layout = QVBoxLayout(inspector)
        inspector_layout.setContentsMargins(13, 13, 13, 13)
        inspector_layout.setSpacing(8)
        inspector_layout.addWidget(self._label("NODE PROPERTIES", "PanelTitle"))
        inspector_layout.addWidget(self._label("TEXT", "Muted"))
        self.node_text = QLineEdit()
        self.node_text.setPlaceholderText("Select a node")
        inspector_layout.addWidget(self.node_text)
        inspector_layout.addWidget(self._label("DETAILS / NOTES", "Muted"))
        self.node_details = QTextEdit()
        self.node_details.setPlaceholderText("Add context or supporting details…")
        self.node_details.setMaximumHeight(180)
        inspector_layout.addWidget(self.node_details)
        self.color_button = self._button("Choose node color…", self.choose_node_color)
        inspector_layout.addWidget(self.color_button)
        inspector_layout.addWidget(self._button("Apply properties", self.apply_node_properties, True))
        inspector_layout.addStretch()
        self.status = self._label("Local mind map · Not saved yet", "Muted")
        self.status.setWordWrap(True)
        inspector_layout.addWidget(self.status)

        splitter.addWidget(library)
        splitter.addWidget(center)
        splitter.addWidget(inspector)
        splitter.setSizes([190, 850, 235])
        root.addWidget(splitter, 1)

        self._inspected = None
        self._node_color = "#1d3554"
        self.new_document(initial=True)
        self.refresh_documents()

    def set_advanced_mode(self, enabled):
        self.advanced_panel.setVisible(bool(enabled))

    def _label(self, text, object_name=None):
        label = QLabel(text)
        if object_name:
            label.setObjectName(object_name)
        return label

    def _button(self, text, callback, primary=False):
        button = QPushButton(text)
        button.setObjectName("Primary" if primary else "Secondary")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        return button

    def _new_node_record(self, text, parent_id=None, position=None, color="#1d3554"):
        point = position or QPointF(0, 0)
        return {
            "id": str(uuid.uuid4()),
            "text": text,
            "details": "",
            "parent_id": parent_id,
            "x": point.x(),
            "y": point.y(),
            "color": color,
            "collapsed": False,
        }

    def _add_node(self, record):
        node = MindMapNode(self, record)
        self.nodes[node.node_id] = node
        self.scene.addItem(node)
        return node

    def _add_edge(self, source, target, related=False):
        edge = MindMapEdge(source, target, related)
        self.scene.addItem(edge)
        self._edge_items.append(edge)
        return edge

    def _rebuild_edges(self):
        for edge in self._edge_items:
            for node in (edge.source, edge.target):
                if edge in node.edges:
                    node.edges.remove(edge)
            self.scene.removeItem(edge)
        self._edge_items.clear()
        for node in self.nodes.values():
            parent = self.nodes.get(node.parent_id)
            if parent:
                self._add_edge(parent, node, False)
        for source_id, target_id in self.relations:
            source, target = self.nodes.get(source_id), self.nodes.get(target_id)
            if source and target and source is not target:
                self._add_edge(source, target, True)

    def _root_nodes(self):
        return [node for node in self.nodes.values() if node.parent_id not in self.nodes]

    def _selected_nodes(self):
        return [item for item in self.scene.selectedItems() if isinstance(item, MindMapNode)]

    def _selected_node(self):
        selected = self._selected_nodes()
        return selected[0] if selected else None

    def add_root(self):
        if self._root_nodes():
            QMessageBox.information(self, "Root already exists", "This map already has a root idea. Add a child or sibling to extend it.")
            return
        node = self._add_node(self._new_node_record("Central idea"))
        node.setSelected(True)
        self._document_changed("Root added")

    def add_child(self):
        parent = self._selected_node() or (self._root_nodes()[0] if self._root_nodes() else None)
        if parent is None:
            self.add_root()
            return
        position = parent.pos() + QPointF(260, 30)
        node = self._add_node(self._new_node_record("New idea", parent.node_id, position, "#203b5b"))
        self._rebuild_edges()
        self.scene.clearSelection()
        node.setSelected(True)
        self.apply_visibility()
        self._document_changed("Child added")

    def add_sibling(self):
        selected = self._selected_node()
        if selected is None:
            self.add_child()
            return
        parent_id = selected.parent_id
        position = selected.pos() + QPointF(0, 110)
        node = self._add_node(self._new_node_record("Related idea", parent_id, position, "#243c54"))
        self._rebuild_edges()
        self.scene.clearSelection()
        node.setSelected(True)
        self.apply_visibility()
        self._document_changed("Sibling added")

    def link_selected(self):
        selected = self._selected_nodes()
        if len(selected) != 2:
            QMessageBox.information(self, "Select two nodes", "Hold Ctrl and select exactly two nodes, then choose Link selected.")
            return
        pair = (selected[0].node_id, selected[1].node_id)
        reverse = (pair[1], pair[0])
        if pair in self.relations or reverse in self.relations:
            self.hint.setText("Those nodes are already linked.")
            return
        self.relations.append(pair)
        self._rebuild_edges()
        self._document_changed("Relationship added")

    def _descendant_ids(self, node_id):
        result = set()
        frontier = [node_id]
        while frontier:
            parent_id = frontier.pop()
            for node in self.nodes.values():
                if node.parent_id == parent_id and node.node_id not in result:
                    result.add(node.node_id)
                    frontier.append(node.node_id)
        return result

    def delete_selected(self):
        selected = self._selected_nodes()
        if not selected:
            return
        remove_ids = set()
        for node in selected:
            remove_ids.add(node.node_id)
            remove_ids.update(self._descendant_ids(node.node_id))
        for node_id in remove_ids:
            node = self.nodes.pop(node_id, None)
            if node:
                self.scene.removeItem(node)
        self.relations = [
            pair for pair in self.relations
            if pair[0] not in remove_ids and pair[1] not in remove_ids
        ]
        self._rebuild_edges()
        if not self.nodes:
            self._add_node(self._new_node_record("Central idea"))
        self._document_changed("Nodes deleted")

    def collapse_selected(self):
        node = self._selected_node()
        if not node:
            return
        node.collapsed = True
        node.update()
        self.apply_visibility()
        self._document_changed("Branch collapsed")

    def expand_all(self):
        for node in self.nodes.values():
            node.collapsed = False
            node.update()
        self.apply_visibility()
        self._document_changed("Branches expanded")

    def apply_visibility(self):
        hidden = set()
        for node in self.nodes.values():
            if node.collapsed:
                hidden.update(self._descendant_ids(node.node_id))
        for node in self.nodes.values():
            node.setVisible(node.node_id not in hidden)
        for edge in self._edge_items:
            edge.setVisible(edge.source.isVisible() and edge.target.isVisible())

    def apply_layout(self, index=None):
        roots = self._root_nodes()
        if not roots:
            return
        self._laying_out = True
        cursor = [0]

        def arrange(node, depth):
            children = [
                child for child in self.nodes.values()
                if child.parent_id == node.node_id and not self._collapsed_ancestors(child)
            ]
            child_positions = [arrange(child, depth + 1) for child in children] if children else []
            if child_positions:
                cross = sum(child_positions) / len(child_positions)
            else:
                cross = cursor[0] * 112
                cursor[0] += 1
            if self.layout_combo.currentIndex() == 0:
                node.setPos(depth * 270, cross)
            else:
                node.setPos(cross, depth * 145)
            return cross

        for root in roots:
            arrange(root, 0)
            cursor[0] += 1
        self._laying_out = False
        self._rebuild_edges()
        self.apply_visibility()
        self._document_changed("Layout arranged")

    def _collapsed_ancestors(self, node):
        parent = self.nodes.get(node.parent_id)
        while parent:
            if parent.collapsed:
                return True
            parent = self.nodes.get(parent.parent_id)
        return False

    def edit_node(self, node):
        from PySide6.QtWidgets import QInputDialog
        text, accepted = QInputDialog.getMultiLineText(self, "Edit idea", "Idea text:", node.text)
        if accepted and text.strip():
            node.text = text.strip()
            node.update()
            if node is self._inspected:
                self.node_text.setText(node.text)
            self._document_changed("Node text edited")

    def _selection_changed(self):
        selected = self._selected_node()
        self._inspected = selected
        enabled = selected is not None
        self.node_text.setEnabled(enabled)
        self.node_details.setEnabled(enabled)
        self.color_button.setEnabled(enabled)
        if selected:
            self.node_text.setText(selected.text)
            self.node_details.setPlainText(selected.details)
            self._node_color = selected.fill
            self.color_button.setText(selected.fill)
        else:
            self.node_text.clear()
            self.node_details.clear()
            self.color_button.setText("Choose node color…")

    def choose_node_color(self):
        if not self._inspected:
            return
        selected = QColorDialog.getColor(QColor(self._node_color), self, "Choose node color")
        if selected.isValid():
            self._node_color = selected.name()
            self.color_button.setText(self._node_color)

    def apply_node_properties(self):
        node = self._inspected
        if not node:
            return
        text = self.node_text.text().strip()
        node.text = text or "Untitled idea"
        node.details = self.node_details.toPlainText()
        node.fill = self._node_color
        node.update()
        self._document_changed("Node properties updated")

    def find_node(self):
        query = self.search.text().strip().casefold()
        if not query:
            return
        found = next(
            (node for node in self.nodes.values()
             if query in node.text.casefold() or query in node.details.casefold()),
            None,
        )
        if not found:
            self.hint.setText("No matching idea found.")
            return
        for parent_id in self._ancestor_ids(found):
            parent = self.nodes.get(parent_id)
            if parent:
                parent.collapsed = False
        self.apply_visibility()
        self.scene.clearSelection()
        found.setSelected(True)
        self.view.centerOn(found)
        self.hint.setText("Found: " + found.text)

    def _ancestor_ids(self, node):
        result = []
        parent = self.nodes.get(node.parent_id)
        while parent:
            result.append(parent.node_id)
            parent = self.nodes.get(parent.parent_id)
        return result

    def fit_all(self):
        bounds = self.scene.itemsBoundingRect()
        if not bounds.isEmpty():
            self.view.fitInView(bounds.adjusted(-90, -90, 90, 90), Qt.AspectRatioMode.KeepAspectRatio)

    def _serialize(self):
        return {
            "format": "flowdesk-mindmap",
            "version": 1,
            "layout": self.layout_combo.currentIndex(),
            "nodes": [
                {
                    "id": node.node_id,
                    "text": node.text,
                    "details": node.details,
                    "parent_id": node.parent_id,
                    "x": node.pos().x(),
                    "y": node.pos().y(),
                    "color": node.fill,
                    "collapsed": node.collapsed,
                }
                for node in self.nodes.values()
            ],
            "relations": [list(pair) for pair in self.relations],
        }

    @staticmethod
    def _validated_ancestor_chain(node_id, records):
        depth = 0
        parent_id = records[node_id].get("parent_id")
        while parent_id is not None:
            depth += 1
            parent_id = records[parent_id].get("parent_id")
        return range(depth)

    def _load_data(self, data):
        """Validate the complete graph before replacing the visible document."""
        if not isinstance(data, dict) or data.get("format") != "flowdesk-mindmap":
            raise ValueError("This file is not a supported Flowdesk mind map.")
        records = data.get("nodes")
        if not isinstance(records, list):
            raise ValueError("Mind-map nodes must be a list.")

        if len(records) > 1000:
            raise ValueError("Mind maps are limited to 1,000 nodes per document.")
        validated = {}
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("Mind-map node records must be objects.")
            node_id = record.get("id")
            if not isinstance(node_id, str) or not node_id.strip() or node_id in validated:
                raise ValueError("Mind-map node IDs must be unique, non-empty strings.")
            parent_id = record.get("parent_id")
            if parent_id is not None and (not isinstance(parent_id, str) or parent_id == node_id):
                raise ValueError(f"Invalid parent reference for node {node_id!r}.")
            try:
                x, y = float(record.get("x", 0)), float(record.get("y", 0))
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid position for node {node_id!r}.") from error
            if not math.isfinite(x) or not math.isfinite(y):
                raise ValueError(f"Non-finite position for node {node_id!r}.")
            if not isinstance(record.get("text", "Idea"), str) or not isinstance(record.get("details", ""), str):
                raise ValueError(f"Invalid text fields for node {node_id!r}.")
            if not isinstance(record.get("collapsed", False), bool):
                raise ValueError(f"Invalid collapsed state for node {node_id!r}.")
            validated[node_id] = dict(record, x=x, y=y)

        for node_id, record in validated.items():
            parent_id = record.get("parent_id")
            if parent_id is not None and parent_id not in validated:
                raise ValueError(f"Node {node_id!r} references a missing parent.")

        # Reject cycles before layout, ancestor lookup, or descendant traversal.
        state = {}
        def visit(node_id):
            marker = state.get(node_id, 0)
            if marker == 1:
                raise ValueError("Mind-map hierarchy contains a cycle.")
            if marker == 2:
                return
            state[node_id] = 1
            parent_id = validated[node_id].get("parent_id")
            if parent_id is not None:
                visit(parent_id)
            state[node_id] = 2

        for node_id in validated:
            visit(node_id)
        if max((len(self._validated_ancestor_chain(node_id, validated)) for node_id in validated), default=0) > 200:
            raise ValueError("Mind-map hierarchy exceeds the supported depth of 200 levels.")

        relations = data.get("relations", [])
        if not isinstance(relations, list):
            raise ValueError("Mind-map relationships must be a list.")
        checked_relations = []
        seen_relations = set()
        for pair in relations:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError("Each mind-map relationship must contain two node IDs.")
            source_id, target_id = pair
            if not isinstance(source_id, str) or not isinstance(target_id, str):
                raise ValueError("Mind-map relationship IDs must be strings.")
            if source_id not in validated or target_id not in validated or source_id == target_id:
                raise ValueError("Mind-map relationship references an invalid node.")
            key = frozenset((source_id, target_id))
            if key not in seen_relations:
                checked_relations.append((source_id, target_id))
                seen_relations.add(key)

        try:
            layout = int(data.get("layout", 0))
        except (TypeError, ValueError) as error:
            raise ValueError("Mind-map layout must be 0 or 1.") from error
        if layout not in (0, 1):
            raise ValueError("Mind-map layout must be 0 or 1.")

        self._restoring = True
        try:
            self.scene.clear()
            self.nodes.clear()
            self.relations = []
            self._edge_items.clear()
            for record in validated.values():
                self._add_node(record)
            self.relations = checked_relations
            self.layout_combo.blockSignals(True)
            self.layout_combo.setCurrentIndex(layout)
            self.layout_combo.blockSignals(False)
            self._rebuild_edges()
            self.apply_visibility()
            self.scene.clearSelection()
            if not self.nodes:
                self._add_node(self._new_node_record("Central idea"))
        finally:
            self._restoring = False

    def _record_history(self):
        snapshot = self._serialize()
        if self._history_index >= 0 and self._history[self._history_index] == snapshot:
            return
        del self._history[self._history_index + 1:]
        self._history.append(snapshot)
        if len(self._history) > 60:
            self._history.pop(0)
        self._history_index = len(self._history) - 1

    def _restore_history(self, data):
        self._load_data(data)
        self._record_history()

    def undo(self):
        if self._history_index > 0:
            self._history_index -= 1
            data = self._history[self._history_index]
            self._restoring = True
            self._load_data(data)
            self._restoring = False
            self._schedule_autosave()

    def redo(self):
        if self._history_index < len(self._history) - 1:
            self._history_index += 1
            data = self._history[self._history_index]
            self._restoring = True
            self._load_data(data)
            self._restoring = False
            self._schedule_autosave()

    def _document_changed(self, message, record_history=True):
        if record_history:
            self._record_history()
        self.status.setText(message + " · Unsaved changes")
        self._schedule_autosave()

    def _schedule_autosave(self, *_):
        if not self._restoring and hasattr(self, "_autosave"):
            self._autosave.start()

    def save_document(self):
        data = json.dumps(self._serialize(), ensure_ascii=False)
        title = self.document_title.text().strip() or "Untitled mind map"
        resource_id = self.document_id or str(uuid.uuid4())
        try:
            with self.db.connect() as connection:
                connection.execute(
                    """INSERT INTO resources(id, resource_type, title, content)
                    VALUES(?, 'mindmap', ?, ?)
                    ON CONFLICT(id) DO UPDATE SET title=excluded.title,
                    content=excluded.content, updated_at=CURRENT_TIMESTAMP""",
                    (resource_id, title, data),
                )
        except Exception as error:
            self.status.setText("Save failed: " + str(error))
            return
        self.document_id = resource_id
        self.status.setText("Saved locally · " + title)
        self.refresh_documents(select_id=resource_id)

    def refresh_documents(self, select_id=None):
        self._loading_library = True
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT id, title FROM resources WHERE resource_type='mindmap' ORDER BY updated_at DESC"
            ).fetchall()
        self.document_list.clear()
        selected_row = -1
        for index, row in enumerate(rows):
            self.document_list.addItem(row["title"])
            self.document_list.item(index).setData(Qt.ItemDataRole.UserRole, row["id"])
            if row["id"] == (select_id or self.document_id):
                selected_row = index
        if selected_row >= 0:
            self.document_list.setCurrentRow(selected_row)
        self._loading_library = False

    def _open_library_row(self, index):
        if self._loading_library or index < 0:
            return
        item = self.document_list.item(index)
        if not item:
            return
        resource_id = item.data(Qt.ItemDataRole.UserRole)
        if resource_id == self.document_id:
            return
        if self._autosave.isActive():
            self._autosave.stop()
            self.save_document()
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT id, title, content FROM resources WHERE id=? AND resource_type='mindmap'",
                (resource_id,),
            ).fetchone()
        if not row:
            return
        try:
            data = json.loads(row["content"])
            self._load_data(data)
        except (ValueError, TypeError, KeyError) as error:
            QMessageBox.warning(self, "Could not open map", str(error))
            return
        self.document_id = row["id"]
        self.document_title.setText(row["title"])
        self._history.clear()
        self._history_index = -1
        self._record_history()
        self.status.setText("Opened locally · " + row["title"])
        self.fit_all()

    def new_document(self, initial=False):
        if not initial and self._autosave.isActive():
            self._autosave.stop()
            self.save_document()
        self.document_id = None
        self.document_title.setText("Untitled mind map")
        self._load_data({
            "format": "flowdesk-mindmap",
            "version": 1,
            "layout": 0,
            "nodes": [],
            "relations": [],
        })
        self._history.clear()
        self._history_index = -1
        self._record_history()
        self.status.setText("New mind map · Unsaved")
        if hasattr(self, "document_list"):
            self._loading_library = True
            self.document_list.clearSelection()
            self._loading_library = False

    def delete_document(self):
        if not self.document_id:
            return
        answer = QMessageBox.question(
            self, "Delete mind map",
            "Delete this saved mind map? This cannot be undone.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        with self.db.connect() as connection:
            connection.execute(
                "DELETE FROM resources WHERE id=? AND resource_type='mindmap'",
                (self.document_id,),
            )
        self.new_document(initial=True)
        self.refresh_documents()
        self.status.setText("Mind map deleted.")

    def export_png(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export mind map", "mind-map.png", "PNG image (*.png)"
        )
        if not path:
            return
        bounds = self.scene.itemsBoundingRect().adjusted(-50, -50, 50, 50)
        if bounds.isEmpty():
            return
        scale = min(2.0, 2600 / max(bounds.width(), bounds.height(), 1))
        image = QImage(
            max(1, int(bounds.width() * scale)),
            max(1, int(bounds.height() * scale)),
            QImage.Format.Format_ARGB32,
        )
        image.fill(BG)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.scene.render(
            painter,
            QRectF(0, 0, image.width(), image.height()),
            bounds,
        )
        painter.end()
        if not image.save(path):
            QMessageBox.warning(self, "Export failed", "The PNG file could not be written.")
        else:
            self.status.setText("Exported PNG · " + Path(path).name)
