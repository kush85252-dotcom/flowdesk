"""Flowdesk Flowchart Studio: shape library, editable nodes, routed connectors and inspector."""
import json
import math
from pathlib import Path
from shiboken6 import isValid

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor, QBrush, QFont, QImage, QPainter, QPainterPath, QPen, QPolygonF,
)
from flowdesk.studios.advanced_tools import create_advanced_panel
from flowdesk.studios.editors import ResourceLinksPanel

from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGraphicsItem,
    QGraphicsPathItem, QGraphicsScene, QGraphicsView, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QSplitter,
    QToolButton, QVBoxLayout, QWidget, QColorDialog,
)

BG = "#0c1421"
PANEL = "#111e2e"
BORDER = "#26384f"
TEXT = "#e8f0fb"
MUTED = "#8fa2bb"
ACCENT = "#68a5ff"
NODE_TYPES = [
    ("Start / End", "terminator"), ("Process", "process"),
    ("Decision", "decision"), ("Input / Output", "input"),
    ("Predefined process", "predefined"), ("Document", "document"),
    ("Database", "database"), ("Manual input", "manual"),
    ("Preparation", "preparation"), ("Delay", "delay"),
    ("On-page connector", "connector"), ("Off-page connector", "offpage"),
]
NODE_DEFAULTS = {
    "process": ("Process", "#203b5b"),
    "decision": ("Decision?", "#4a3b66"),
    "terminator": ("Start / End", "#174d50"),
    "input": ("Input / Output", "#244b62"),
    "predefined": ("Subprocess", "#29465f"),
    "document": ("Document", "#3d4661"),
    "database": ("Database", "#315064"),
    "manual": ("Manual input", "#4a4a35"),
    "preparation": ("Preparation", "#4c3e2c"),
    "delay": ("Delay", "#4b3a45"),
    "connector": ("A", "#315064"),
    "offpage": ("Off-page", "#315064"),
}


def color(value):
    return QColor(value)


class FlowNode(QGraphicsItem):
    WIDTH, HEIGHT = 172.0, 76.0

    def __init__(self, text, kind="process", fill=None, stroke="#6f9bc8"):
        super().__init__()
        self.text = text
        self.kind = kind if kind in NODE_DEFAULTS else "process"
        self.fill = fill or NODE_DEFAULTS[self.kind][1]
        self.stroke = stroke
        self.width, self.height = self.WIDTH, self.HEIGHT
        self.edges = []
        self.connection_hover = False
        self.connection_target = False
        self.setAcceptHoverEvents(True)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setZValue(2)

    def boundingRect(self):
        # Extra room is reserved for the four floating connection handles.
        extra = 23
        return QRectF(-self.width / 2 - extra, -self.height / 2 - extra,
                      self.width + extra * 2, self.height + extra * 2)

    def hoverEnterEvent(self, event):
        self.connection_hover = True
        self.update()
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self.connection_hover = False
        self.update()
        super().hoverLeaveEvent(event)

    def boundary_point(self, direction):
        """Return the exact outline intersection along a ray from the node centre."""
        dx, dy = direction.x(), direction.y()
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return QPointF(0, 0)
        dx, dy = dx / length, dy / length
        path = self.outline()
        low, high = 0.0, max(self.width, self.height) * 1.5
        for _ in range(24):
            mid = (low + high) / 2
            if path.contains(QPointF(dx * mid, dy * mid)):
                low = mid
            else:
                high = mid
        return QPointF(dx * low, dy * low)

    def port_points(self):
        gap = 15
        return {
            "north": QPointF(0, -self.height / 2 - gap),
            "east": QPointF(self.width / 2 + gap, 0),
            "south": QPointF(0, self.height / 2 + gap),
            "west": QPointF(-self.width / 2 - gap, 0),
        }

    def outline(self):
        w, h = self.width, self.height
        r = QRectF(-w / 2, -h / 2, w, h)
        p = QPainterPath()
        if self.kind == "decision":
            p.moveTo(0, -h / 2); p.lineTo(w / 2, 0)
            p.lineTo(0, h / 2); p.lineTo(-w / 2, 0); p.closeSubpath()
        elif self.kind == "terminator":
            p.addRoundedRect(r, h / 2, h / 2)
        elif self.kind == "input":
            p.moveTo(-w / 2 + 20, -h / 2); p.lineTo(w / 2, -h / 2)
            p.lineTo(w / 2 - 20, h / 2); p.lineTo(-w / 2, h / 2); p.closeSubpath()
        elif self.kind == "predefined":
            p.addRect(r)
        elif self.kind == "document":
            p.moveTo(-w/2, -h/2); p.lineTo(w/2, -h/2)
            p.lineTo(w/2, h/2-10); p.cubicTo(w/4, h/2+8, -w/4, h/2-18, -w/2, h/2-5)
            p.closeSubpath()
        elif self.kind == "database":
            p.addEllipse(r)
        elif self.kind == "manual":
            p.moveTo(-w/2, -h/2+12); p.lineTo(w/2, -h/2-8)
            p.lineTo(w/2, h/2); p.lineTo(-w/2, h/2); p.closeSubpath()
        elif self.kind == "preparation":
            p.moveTo(-w/2+18, -h/2); p.lineTo(w/2-18, -h/2)
            p.lineTo(w/2, 0); p.lineTo(w/2-18, h/2)
            p.lineTo(-w/2+18, h/2); p.lineTo(-w/2, 0); p.closeSubpath()
        elif self.kind == "delay":
            p.moveTo(-w/2, -h/2); p.lineTo(w/4, -h/2)
            p.arcTo(QRectF(w/4-h/2, -h/2, h, h), 90, -180)
            p.lineTo(-w/2, h/2); p.closeSubpath()
        elif self.kind == "connector":
            p.addEllipse(QRectF(-h/2, -h/2, h, h))
        elif self.kind == "offpage":
            p.moveTo(-w/2, -h/2); p.lineTo(w/2, -h/2)
            p.lineTo(0, h/2); p.closeSubpath()
        else:
            p.addRoundedRect(r, 10, 10)
        if self.kind == "predefined":
            p.moveTo(-w/2+12, -h/2); p.lineTo(-w/2+12, h/2)
            p.moveTo(w/2-12, -h/2); p.lineTo(w/2-12, h/2)
        return p

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        selected = self.isSelected()
        painter.setBrush(QBrush(color(self.fill)))
        painter.setPen(QPen(color(ACCENT if selected else self.stroke), 2.4 if selected else 1.6))
        path = self.outline()
        painter.drawPath(path)
        if self.kind == "database":
            painter.setPen(QPen(color(self.stroke), 1.2))
            painter.drawLine(QPointF(-self.width/2, 0), QPointF(self.width/2, 0))
        painter.setPen(color(TEXT))
        font = QFont("Segoe UI", 9)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(QRectF(-self.width/2+12, -self.height/2+8,
                                self.width-24, self.height-16),
                         Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.text)
        if selected or self.connection_hover:
            # Draw subtle floating arrows outside the shape, like a diagram editor.
            directions = {
                "north": (QPointF(0, -1),),
                "east": (QPointF(1, 0),),
                "south": (QPointF(0, 1),),
                "west": (QPointF(-1, 0),),
            }
            for name, point in self.port_points().items():
                active = self.connection_target
                painter.setPen(QPen(color("#74b4ff" if active else "#9bbce4"), 1.5))
                painter.setBrush(QBrush(color("#173b60" if active else "#13263d")))
                painter.drawEllipse(point, 8.5, 8.5)
                direction = directions[name][0]
                tip = QPointF(point.x() + direction.x()*3.5, point.y() + direction.y()*3.5)
                back = QPointF(point.x() - direction.x()*2.5, point.y() - direction.y()*2.5)
                side_a = QPointF(back.x() - direction.y()*3.2, back.y() + direction.x()*3.2)
                side_b = QPointF(back.x() + direction.y()*3.2, back.y() - direction.x()*3.2)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(color("#e8f3ff")))
                painter.drawPolygon(QPolygonF([tip, side_a, side_b]))

    def itemChange(self, change, value):
        result = super().itemChange(change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for edge in list(self.edges):
                edge.update_path()
        return result


class FlowEdge(QGraphicsPathItem):
    def __init__(self, source, target, label="", style="elbow", source_port="auto"):
        super().__init__()
        self.source, self.target = source, target
        self.label, self.style = label, style
        self.source_port = source_port
        self.stroke = "#91a9c6"
        self.source.edges.append(self)
        self.target.edges.append(self)
        self.setZValue(1)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.update_path()

    def update_path(self):
        a, b = self.source.scenePos(), self.target.scenePos()
        delta = QPointF(b.x() - a.x(), b.y() - a.y())
        if self.source_port == "auto":
            source_direction = delta
        else:
            source_direction = {
                "north": QPointF(0, -1), "east": QPointF(1, 0),
                "south": QPointF(0, 1), "west": QPointF(-1, 0),
            }.get(self.source_port, delta)
        target_direction = QPointF(-delta.x(), -delta.y())
        start_local = self.source.boundary_point(source_direction)
        end_local = self.target.boundary_point(target_direction)
        start = self.source.mapToScene(start_local)
        end = self.target.mapToScene(end_local)
        dx, dy = end.x()-start.x(), end.y()-start.y()
        path = QPainterPath(start)
        if self.style == "straight":
            path.lineTo(end)
        elif self.style == "curved":
            distance = max(36.0, math.hypot(dx, dy) * .42)
            sx = 1 if source_direction.x() >= 0 else -1
            sy = 1 if source_direction.y() >= 0 else -1
            if abs(source_direction.x()) >= abs(source_direction.y()):
                c1 = QPointF(start.x() + sx*distance, start.y())
                c2 = QPointF(end.x() - sx*distance, end.y())
            else:
                c1 = QPointF(start.x(), start.y() + sy*distance)
                c2 = QPointF(end.x(), end.y() - sy*distance)
            path.cubicTo(c1, c2, end)
        else:
            # Orthogonal routing leaves each shape in the direction of its port.
            if abs(source_direction.x()) >= abs(source_direction.y()):
                lead = QPointF(start.x() + (18 if source_direction.x() >= 0 else -18), start.y())
                tail = QPointF(end.x() + (18 if target_direction.x() >= 0 else -18), end.y())
                mid_x = (lead.x() + tail.x()) / 2
                path.lineTo(lead)
                path.lineTo(mid_x, lead.y())
                path.lineTo(mid_x, tail.y())
                path.lineTo(tail)
            else:
                lead = QPointF(start.x(), start.y() + (18 if source_direction.y() >= 0 else -18))
                tail = QPointF(end.x(), end.y() + (18 if target_direction.y() >= 0 else -18))
                mid_y = (lead.y() + tail.y()) / 2
                path.lineTo(lead)
                path.lineTo(lead.x(), mid_y)
                path.lineTo(tail.x(), mid_y)
                path.lineTo(tail)
            path.lineTo(end)
        self.setPath(path)
        self.update()

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(color(ACCENT if self.isSelected() else self.stroke), 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self.path())
        end = self.path().pointAtPercent(1.0)
        before = self.path().pointAtPercent(.97)
        angle = math.atan2(end.y()-before.y(), end.x()-before.x())
        size = 10
        arrow = QPolygonF([
            end,
            QPointF(end.x()-size*math.cos(angle-.48), end.y()-size*math.sin(angle-.48)),
            QPointF(end.x()-size*math.cos(angle+.48), end.y()-size*math.sin(angle+.48)),
        ])
        painter.setBrush(QBrush(color(ACCENT if self.isSelected() else self.stroke)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(arrow)
        if self.label:
            mid = self.path().pointAtPercent(.5)
            painter.setPen(color("#dce8f8"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
            painter.drawText(QRectF(mid.x()-45, mid.y()-20, 90, 18),
                             Qt.AlignmentFlag.AlignCenter, self.label)


class FlowScene(QGraphicsScene):
    node_selected = Signal(object)
    connect_clicked = Signal(object)
    connect_dragged = Signal(object, object, str)
    edit_committed = Signal()

    def __init__(self):
        super().__init__()
        self.setSceneRect(-2400, -1800, 4800, 3600)
        self.connect_mode = False
        self.connect_source = None
        self._drag_connect_source = None
        self._drag_connect_preview = None
        self._drag_connect_port = "auto"
        self._hover_candidates = []

    def _node_at(self, position):
        if not self.views():
            return None
        view = self.views()[0]
        for item in self.items(position, Qt.ItemSelectionMode.IntersectsItemShape,
                               Qt.SortOrder.DescendingOrder, view.transform()):
            if isinstance(item, FlowNode):
                return item
        return None

    def _port_at(self, node, scene_position):
        local = node.mapFromScene(scene_position)
        for name, point in node.port_points().items():
            if math.hypot(local.x()-point.x(), local.y()-point.y()) <= 12:
                return name
        return None

    def _set_connection_target(self, node):
        for candidate in self._hover_candidates:
            try:
                if isValid(candidate) and candidate.scene() is self:
                    if candidate is not node and candidate.connection_target:
                        candidate.connection_target = False
                        candidate.update()
            except RuntimeError:
                continue

        try:
            if node is not None and (not isValid(node) or node.scene() is not self):
                node = None
        except RuntimeError:
            node = None
        self._hover_candidates = [node] if node is not None else []
        if node is not None:
            try:
                if not node.connection_target:
                    node.connection_target = True
                    node.update()
            except RuntimeError:
                self._hover_candidates.clear()

    def _reset_interaction_state(self):
        self._set_connection_target(None)
        preview = self._drag_connect_preview
        self._drag_connect_preview = None
        if preview is not None:
            try:
                if isValid(preview) and preview.scene() is self:
                    self.removeItem(preview)
            except RuntimeError:
                pass
        self._drag_connect_source = None
        self._drag_connect_port = "auto"
        self.connect_source = None

    def clear(self):
        self._reset_interaction_state()
        super().clear()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self.connect_mode:
            node = self._node_at(event.scenePos())
            if node:
                port = self._port_at(node, event.scenePos())
                if port:
                    self._drag_connect_source = node
                    self._drag_connect_port = port
                    self._drag_connect_preview = QGraphicsPathItem()
                    preview_pen = QPen(color("#79b8ff"), 2.2, Qt.PenStyle.DashLine)
                    preview_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                    self._drag_connect_preview.setPen(preview_pen)
                    self._drag_connect_preview.setZValue(5)
                    self._drag_connect_preview.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
                    self.addItem(self._drag_connect_preview)
                    start = node.mapToScene(node.boundary_point({
                        "north": QPointF(0, -1), "east": QPointF(1, 0),
                        "south": QPointF(0, 1), "west": QPointF(-1, 0),
                    }[port]))
                    self._drag_connect_preview.setPath(QPainterPath(start))
                    node.setSelected(True)
                    self.node_selected.emit(node)
                    event.accept()
                    return
        if self.connect_mode and event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.scenePos(), self.views()[0].transform()) if self.views() else None
            node = item
            while node and not isinstance(node, FlowNode):
                node = node.parentItem()
            if isinstance(node, FlowNode):
                if self.connect_source is None:
                    self.connect_source = node
                    node.setSelected(True)
                    self.node_selected.emit(node)
                elif node is not self.connect_source:
                    self.connect_clicked.emit(node)
                    self.connect_source = None
                event.accept()
                return
        super().mousePressEvent(event)
        selected = self.selectedItems()
        self.node_selected.emit(selected[0] if selected else None)

    def mouseMoveEvent(self, event):
        source = self._drag_connect_source
        preview = self._drag_connect_preview
        if source is not None or preview is not None:
            try:
                if (source is None or preview is None or not isValid(source)
                        or not isValid(preview) or source.scene() is not self
                        or preview.scene() is not self):
                    self._reset_interaction_state()
                    event.accept()
                    return
            except RuntimeError:
                self._reset_interaction_state()
                event.accept()
                return
            target = self._node_at(event.scenePos())
            self._set_connection_target(target if target is not source else None)
            start = source.mapToScene(source.boundary_point({
                "north": QPointF(0, -1), "east": QPointF(1, 0),
                "south": QPointF(0, 1), "west": QPointF(-1, 0),
            }[self._drag_connect_port]))
            end = target.mapToScene(target.boundary_point(
                QPointF(start.x()-target.scenePos().x(), start.y()-target.scenePos().y())
            )) if target and target is not source else event.scenePos()
            path = QPainterPath(start)
            if target and target is not source:
                midpoint = QPointF((start.x()+end.x())/2, (start.y()+end.y())/2)
                path.lineTo(midpoint)
                path.lineTo(end)
            else:
                path.lineTo(end)
            self._drag_connect_preview.setPath(path)
            event.accept()
            return
        target = self._node_at(event.scenePos())
        self._set_connection_target(target)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        source = self._drag_connect_source
        if source is not None:
            try:
                if not isValid(source) or source.scene() is not self:
                    self._reset_interaction_state()
                    event.accept()
                    return
            except RuntimeError:
                self._reset_interaction_state()
                event.accept()
                return

            target = self._node_at(event.scenePos())
            try:
                if target is not None and (not isValid(target) or target.scene() is not self):
                    target = None
            except RuntimeError:
                target = None

            port = self._drag_connect_port
            self._reset_interaction_state()
            if target is not None and target is not source:
                self.connect_dragged.emit(source, target, port)
            event.accept()
            self.edit_committed.emit()
            return
        super().mouseReleaseEvent(event)
        self.edit_committed.emit()


class FlowView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setBackgroundBrush(color(BG))
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.grid_enabled = True

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, color(BG))
        if not self.grid_enabled:
            return
        step = 24
        left = math.floor(rect.left()/step)*step
        top = math.floor(rect.top()/step)*step
        painter.setPen(QPen(color("#172538"), 1))
        x = left
        while x < rect.right():
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            x += step
        y = top
        while y < rect.bottom():
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            y += step
        painter.setPen(QPen(color("#22354c"), 1))
        painter.drawPoint(QPointF(0, 0))

    def wheelEvent(self, event):
        factor = 1.12 if event.angleDelta().y() > 0 else 1/1.12
        self.scale(factor, factor)


class FlowchartStudio(QWidget):
    def __init__(self, database=None):
        super().__init__()
        self.db = database
        self.resource_id = "flowchart-workspace"
        self._ready_for_persistence = False
        self.nodes = []
        self.edges = []
        self.current_path = None
        self._build_ui()
        saved = self.db.get_resource(self.resource_id) if self.db else None
        if saved and saved["content"]:
            try:
                self.load_project_data(json.loads(saved["content"]))
            except (ValueError, TypeError, KeyError, json.JSONDecodeError):
                self._create_starter_diagram()
        else:
            self._create_starter_diagram()
        self.view.centerOn(0, 40)
        self._ready_for_persistence = True
        self._record_history()

    def _create_starter_diagram(self):
        self.add_node("Start", "terminator", QPointF(0, -180))
        self.add_node("Process", "process", QPointF(0, -40))
        self.add_node("Decision?", "decision", QPointF(0, 110))
        self.add_node("End", "terminator", QPointF(0, 270))
        self._connect_pair(self.nodes[0], self.nodes[1])
        self._connect_pair(self.nodes[1], self.nodes[2])
        self._connect_pair(self.nodes[2], self.nodes[3])
        self.scene.clearSelection()

    def set_advanced_mode(self, enabled):
        self.advanced_panel.setVisible(bool(enabled))

    def update_selection_count(self):
        label = getattr(self, "selection_count_label", None)
        if label is None:
            return
        try:
            label.setText(f"{len(self.scene.selectedItems())} selected item(s)")
        except RuntimeError:
            pass

    def _button(self, text, callback, primary=False):
        b = QPushButton(text)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setObjectName("Primary" if primary else "Secondary")
        b.clicked.connect(callback)
        return b

    def _build_ui(self):
        self.setStyleSheet("""
            QWidget { color:#e8f0fb; font-family:'Segoe UI'; font-size:10pt; }
            QWidget#FlowRoot { background:#0d1725; }
            QFrame#Panel { background:#111e2e; border:1px solid #26384f; border-radius:10px; }
            QLabel#PanelHead { color:#e8f0fb; font-size:10pt; font-weight:700; }
            QLabel#Muted { color:#8fa2bb; font-size:8pt; }
            QPushButton#Primary { background:#397ed8; border:1px solid #6aa5ff; border-radius:7px; padding:8px 12px; font-weight:700; }
            QPushButton#Primary:hover { background:#5595ed; }
            QPushButton#Secondary, QToolButton { background:#1a2a3e; border:1px solid #30445e; border-radius:7px; padding:7px 10px; color:#dce8f8; }
            QPushButton#Secondary:hover, QToolButton:hover { background:#263c57; }
            QLineEdit, QComboBox, QDoubleSpinBox { background:#0c1725; border:1px solid #30445e; border-radius:6px; padding:7px; color:#e8f0fb; }
            QScrollArea { border:0; background:#111e2e; }
            QScrollArea QWidget#qt_scrollarea_viewport { background:#111e2e; }
            QWidget#ShapePaletteBody { background:#111e2e; }
            QScrollBar:vertical { background:#0c1725; width:9px; margin:2px; border-radius:4px; }
            QScrollBar::handle:vertical { background:#30445e; min-height:24px; border-radius:4px; }
            QScrollBar::handle:vertical:hover { background:#48688e; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 12)
        root.setSpacing(10)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        left = self._panel("SHAPES")
        left.setMinimumWidth(185); left.setMaximumWidth(230)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(12, 12, 12, 12)
        left_layout.addWidget(self._label("Add a shape to the canvas", "Muted"))
        self.shape_search = QLineEdit()
        self.shape_search.setPlaceholderText("Search shapes…")
        self.shape_search.textChanged.connect(self.filter_shapes)
        left_layout.addWidget(self.shape_search)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        shape_body = QWidget()
        shape_body.setObjectName("ShapePaletteBody")
        shape_body.setStyleSheet("background-color: #111e2e;")
        scroll.setStyleSheet("QScrollArea { background-color: #111e2e; border: 0; } QScrollArea QWidget#qt_scrollarea_viewport { background-color: #111e2e; }")
        self.shape_list = QVBoxLayout(shape_body)
        self.shape_list.setContentsMargins(0, 4, 0, 0)
        self.shape_list.setSpacing(6)
        self.shape_buttons = []
        for title, kind in NODE_TYPES:
            button = self._button("◇   " + title, lambda checked=False, k=kind: self.add_from_palette(k))
            button.setToolTip("Add " + title)
            button.setStyleSheet("text-align:left;padding:9px;")
            button.setProperty("search_text", title.lower())
            self.shape_list.addWidget(button)
            self.shape_buttons.append(button)
        self.shape_list.addStretch()
        scroll.setWidget(shape_body)
        left_layout.addWidget(scroll, 1)
        left_layout.addWidget(self._label("Add a shape, then hover it to reveal connection arrows.", "Muted"))

        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(8)
        canvas_bar = QHBoxLayout()
        self.palette_toggle = self._button("Shapes", self.toggle_palette)
        self.inspector_toggle = self._button("Inspector", self.toggle_inspector)
        canvas_bar.addWidget(self.palette_toggle)
        canvas_bar.addWidget(self.inspector_toggle)
        canvas_bar.addStretch()
        self.canvas_hint = self._label("HOVER A SHAPE  •  DRAG A BLUE ARROW TO CONNECT  •  DRAG BODY TO MOVE", "Muted")
        canvas_bar.addWidget(self.canvas_hint)
        center_layout.addLayout(canvas_bar)
        self.scene = FlowScene()
        self.advanced_panel = create_advanced_panel('flowchart', self)
        root.addWidget(self.advanced_panel)
        self.view = FlowView(self.scene)
        self.scene.node_selected.connect(self.inspect_item)
        self.scene.edit_committed.connect(self._record_history)
        self.scene.connect_clicked.connect(self.finish_connection)
        self.scene.connect_dragged.connect(self.finish_drag_connection)
        center_layout.addWidget(self.view, 1)

        right = self._panel("INSPECTOR")
        right.setMinimumWidth(205); right.setMaximumWidth(260)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(13, 13, 13, 13)
        right_layout.setSpacing(9)
        self.inspector_title = self._label("Nothing selected", "PanelHead")
        right_layout.addWidget(self.inspector_title)
        right_layout.addWidget(self._label("LABEL", "Muted"))
        self.label_edit = QLineEdit()
        self.label_edit.setPlaceholderText("Select a shape")
        self.label_edit.editingFinished.connect(self.apply_label)
        right_layout.addWidget(self.label_edit)
        right_layout.addWidget(self._label("SHAPE TYPE", "Muted"))
        self.kind_combo = QComboBox()
        self.kind_combo.addItems([x[0] for x in NODE_TYPES])
        self.kind_combo.currentIndexChanged.connect(self.apply_kind)
        right_layout.addWidget(self.kind_combo)
        right_layout.addWidget(self._label("FILL COLOR", "Muted"))
        self.fill_button = self._button("Choose fill…", self.choose_fill)
        right_layout.addWidget(self.fill_button)
        right_layout.addWidget(self._label("WIDTH", "Muted"))
        self.width_spin = QDoubleSpinBox()
        self.width_spin.setRange(70, 420); self.width_spin.setValue(172); self.width_spin.setSuffix(" px")
        self.width_spin.valueChanged.connect(self.apply_size)
        right_layout.addWidget(self.width_spin)
        right_layout.addWidget(self._label("HEIGHT", "Muted"))
        self.height_spin = QDoubleSpinBox()
        self.height_spin.setRange(44, 260); self.height_spin.setValue(76); self.height_spin.setSuffix(" px")
        self.height_spin.valueChanged.connect(self.apply_size)
        right_layout.addWidget(self.height_spin)
        right_layout.addWidget(self._label("CONNECTOR STYLE", "Muted"))
        self.edge_style = QComboBox()
        self.edge_style.addItems(["Elbow", "Straight", "Curved"])
        self.edge_style.currentIndexChanged.connect(self.apply_edge_style)
        right_layout.addWidget(self.edge_style)
        right_layout.addWidget(self._label("CONNECTOR LABEL", "Muted"))
        self.edge_label = QLineEdit()
        self.edge_label.setPlaceholderText("e.g. Yes / No")
        self.edge_label.editingFinished.connect(self.apply_edge_label)
        right_layout.addWidget(self.edge_label)
        right_layout.addSpacing(8)
        right_layout.addWidget(self._button("Delete selected", self.delete_selected))
        right_layout.addWidget(self._button("Duplicate", self.duplicate_selected))
        right_layout.addStretch()
        if self.db is not None:
            self.links_panel = ResourceLinksPanel(self.db, lambda: self.resource_id)
            right_layout.addWidget(self.links_panel)
        right_layout.addWidget(self._label("FLOWDESK  •  LOCAL-FIRST", "Muted"))

        self.palette_panel = left
        self.inspector_panel = right
        splitter.addWidget(left); splitter.addWidget(center); splitter.addWidget(right)
        splitter.setSizes([205, 850, 230])
        root.addWidget(splitter, 1)
        self._history = []
        self._history_index = -1
        self._record_history()

    def toggle_palette(self):
        visible = not self.palette_panel.isVisible()
        self.palette_panel.setVisible(visible)
        self.palette_toggle.setText("Hide shapes" if visible else "Show shapes")

    def toggle_inspector(self):
        visible = not self.inspector_panel.isVisible()
        self.inspector_panel.setVisible(visible)
        self.inspector_toggle.setText("Hide inspector" if visible else "Show inspector")

    def _panel(self, title):
        panel = QFrame()
        panel.setObjectName("Panel")
        panel.setFrameShape(QFrame.Shape.StyledPanel)
        panel.setProperty("panel_title", title)
        return panel

    def _label(self, text, name=None):
        label = QLabel(text)
        if name: label.setObjectName(name)
        return label

    # Compatibility methods used by the main window's quick-add toolbar.
    def add_process(self):
        self.add_from_palette("process")

    def add_decision(self):
        self.add_from_palette("decision")

    def add_from_palette(self, kind):
        text, fill = NODE_DEFAULTS[kind]
        offset = len(self.nodes) % 5
        self.add_node(text, kind, self.view.mapToScene(self.view.viewport().rect().center()) + QPointF(offset*22, offset*18))
        self._record_history()

    def add_node(self, text, kind="process", position=None, fill=None, stroke="#6f9bc8", width=172, height=76):
        node = FlowNode(text, kind, fill, stroke)
        node.width, node.height = float(width), float(height)
        self.scene.addItem(node)
        if position is None:
            position = self.view.mapToScene(self.view.viewport().rect().center()) if hasattr(self, "view") else QPointF(0, 0)
        node.setPos(position)
        self.nodes.append(node)
        self.scene.clearSelection()
        node.setSelected(True)
        self.inspect_item(node)
        return node

    def _connect_pair(self, source, target, label="", style="elbow", stroke="#91a9c6", source_port="auto"):
        edge = FlowEdge(source, target, label, style, source_port)
        edge.stroke = stroke
        self.scene.addItem(edge)
        self.edges.append(edge)
        edge.update_path()
        return edge

    def toggle_connect(self):
        self.scene.connect_mode = not self.scene.connect_mode
        self.scene.connect_source = None
        self.connect_button.setText("Cancel connect" if self.scene.connect_mode else "↗ Connect")
        self.canvas_hint.setText("CLICK SOURCE, THEN TARGET" if self.scene.connect_mode else "HOVER A SHAPE  •  DRAG A BLUE ARROW TO CONNECT  •  DRAG BODY TO MOVE")

    def select_tool(self):
        self.view.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.scene.connect_mode = False
        self.scene.connect_source = None
        self.connect_button.setText("↗ Connect")
        self.canvas_hint.setText("SELECT  •  DRAG TO MOVE  •  CTRL+CLICK TO MULTI-SELECT")

    def finish_drag_connection(self, source, target, source_port="auto"):
        if source is not target and not any(
            edge.source is source and edge.target is target and edge.source_port == source_port
            for edge in self.edges
        ):
            self._connect_pair(source, target, source_port=source_port)
            self.scene.clearSelection()
            target.setSelected(True)
            self.inspect_item(target)
            self._record_history()

    def finish_connection(self, target):
        source = self.scene.connect_source
        if source and target is not source:
            self._connect_pair(source, target)
            self._record_history()
        self.scene.connect_mode = False
        self.scene.connect_source = None
        self.connect_button.setText("↗ Connect")
        self.canvas_hint.setText("SELECT  •  DRAG TO MOVE  •  CTRL+CLICK TO MULTI-SELECT")

    def inspect_item(self, item):
        self._inspected = item
        is_node = isinstance(item, FlowNode)
        is_edge = isinstance(item, FlowEdge)
        self.inspector_title.setText("Shape properties" if is_node else "Connector properties" if is_edge else "Nothing selected")
        widgets = [self.label_edit, self.kind_combo, self.fill_button, self.width_spin, self.height_spin]
        for widget in widgets: widget.setEnabled(is_node)
        self.edge_style.setEnabled(is_edge)
        self.edge_label.setEnabled(is_edge)
        if is_node:
            self.label_edit.setText(item.text)
            self.kind_combo.blockSignals(True)
            self.kind_combo.setCurrentIndex(next((i for i, pair in enumerate(NODE_TYPES) if pair[1] == item.kind), 0))
            self.kind_combo.blockSignals(False)
            self.width_spin.blockSignals(True); self.height_spin.blockSignals(True)
            self.width_spin.setValue(item.width); self.height_spin.setValue(item.height)
            self.width_spin.blockSignals(False); self.height_spin.blockSignals(False)
            self.fill_button.setText(item.fill)
        elif is_edge:
            self.edge_style.blockSignals(True)
            self.edge_style.setCurrentIndex({"elbow":0, "straight":1, "curved":2}.get(item.style, 0))
            self.edge_style.blockSignals(False)
            self.edge_label.setText(item.label)

    def apply_label(self):
        item = getattr(self, "_inspected", None)
        if isinstance(item, FlowNode) and self.label_edit.text().strip():
            item.text = self.label_edit.text().strip(); item.update(); self._record_history()

    def apply_kind(self, index):
        item = getattr(self, "_inspected", None)
        if isinstance(item, FlowNode):
            kind = NODE_TYPES[index][1]
            item.kind = kind
            item.fill = NODE_DEFAULTS[kind][1]
            item.update(); self.fill_button.setText(item.fill); self._record_history()

    def choose_fill(self):
        item = getattr(self, "_inspected", None)
        if not isinstance(item, FlowNode): return
        chosen = QColorDialog.getColor(color(item.fill), self, "Choose shape fill")
        if chosen.isValid():
            item.fill = chosen.name(); item.update(); self.fill_button.setText(item.fill); self._record_history()

    def apply_size(self):
        item = getattr(self, "_inspected", None)
        if isinstance(item, FlowNode):
            item.prepareGeometryChange()
            item.width = self.width_spin.value(); item.height = self.height_spin.value()
            item.update()
            for edge in item.edges: edge.update_path()
            self._record_history()

    def apply_edge_style(self, index):
        item = getattr(self, "_inspected", None)
        if isinstance(item, FlowEdge):
            item.style = ["elbow", "straight", "curved"][index]
            item.update_path(); self._record_history()

    def apply_edge_label(self):
        item = getattr(self, "_inspected", None)
        if isinstance(item, FlowEdge):
            item.label = self.edge_label.text().strip(); item.update(); self._record_history()

    def delete_selected(self):
        selected = self.scene.selectedItems()
        for item in selected:
            if isinstance(item, FlowNode):
                for edge in list(item.edges):
                    if edge in self.edges:
                        self.edges.remove(edge)
                        if edge.source and edge in edge.source.edges: edge.source.edges.remove(edge)
                        if edge.target and edge in edge.target.edges: edge.target.edges.remove(edge)
                        self.scene.removeItem(edge)
                if item in self.nodes: self.nodes.remove(item)
            elif isinstance(item, FlowEdge) and item in self.edges:
                self.edges.remove(item)
                if item in item.source.edges: item.source.edges.remove(item)
                if item in item.target.edges: item.target.edges.remove(item)
            self.scene.removeItem(item)
        self.inspect_item(None)
        self._record_history()

    def duplicate_selected(self):
        selected = [item for item in self.scene.selectedItems() if isinstance(item, FlowNode)]
        if not selected:
            item = getattr(self, "_inspected", None)
            selected = [item] if isinstance(item, FlowNode) else []
        if not selected:
            return

        copies = {}
        for item in selected:
            clone = self.add_node(
                item.text, item.kind, item.pos() + QPointF(28, 28),
                item.fill, item.stroke, item.width, item.height,
            )
            copies[item] = clone
        # Preserve connectors whose two endpoints are both part of the duplicated selection.
        for edge in list(self.edges):
            if edge.source in copies and edge.target in copies:
                self._connect_pair(
                    copies[edge.source], copies[edge.target], edge.label,
                    edge.style, edge.stroke, edge.source_port,
                )
        self.scene.clearSelection()
        for clone in copies.values():
            clone.setSelected(True)
        self.inspect_item(next(iter(copies.values())))
        self._record_history()

    def filter_shapes(self, query):
        query = query.strip().lower()
        for button in self.shape_buttons:
            button.setVisible(query in button.property("search_text"))

    def fit_all(self):
        bounds = self.scene.itemsBoundingRect()
        if not bounds.isEmpty():
            self.view.fitInView(bounds.adjusted(-100, -100, 100, 100), Qt.AspectRatioMode.KeepAspectRatio)

    def toggle_grid(self):
        self.view.grid_enabled = not self.view.grid_enabled
        self.grid_button.setText("Grid ✓" if self.view.grid_enabled else "Grid")
        self.view.viewport().update()

    def _serialize(self):
        node_ids = {node: str(i) for i, node in enumerate(self.nodes)}
        return {
            "format": "flowdesk-flowchart", "version": 2,
            "nodes": [{"id": node_ids[n], "text": n.text, "kind": n.kind,
                       "x": n.pos().x(), "y": n.pos().y(), "fill": n.fill,
                       "stroke": n.stroke, "width": n.width, "height": n.height}
                      for n in self.nodes],
            "connectors": [{"source": node_ids[e.source], "target": node_ids[e.target],
                            "label": e.label, "style": e.style, "stroke": e.stroke, "source_port": e.source_port}
                           for e in self.edges],
        }

    @staticmethod
    def _validate_diagram_data(data):
        """Return normalized diagram records without mutating the current scene."""
        if not isinstance(data, dict) or data.get("format") != "flowdesk-flowchart":
            raise ValueError("Unsupported Flowdesk flowchart document.")
        nodes = data.get("nodes")
        connectors = data.get("connectors", [])
        if not isinstance(nodes, list) or not isinstance(connectors, list):
            raise ValueError("Flowchart nodes and connectors must be lists.")
        if len(nodes) > 10000 or len(connectors) > 20000:
            raise ValueError("Flowchart exceeds the supported document size.")

        normalized_nodes = []
        node_ids = set()
        for index, record in enumerate(nodes):
            if not isinstance(record, dict):
                raise ValueError("Flowchart node records must be objects.")
            node_id = str(record.get("id", index))
            if not node_id or node_id in node_ids:
                raise ValueError("Flowchart node IDs must be unique and non-empty.")
            node_ids.add(node_id)
            if not isinstance(record.get("text", "Node"), str):
                raise ValueError(f"Flowchart node {node_id!r} has invalid text.")
            if not isinstance(record.get("fill", "#203b5b"), str) or not isinstance(record.get("stroke", "#6f9bc8"), str):
                raise ValueError(f"Flowchart node {node_id!r} has invalid colors.")
            try:
                x, y = float(record.get("x", 0)), float(record.get("y", 0))
                width, height = float(record.get("width", 172)), float(record.get("height", 76))
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid geometry for flowchart node {node_id!r}.") from error
            if not all(math.isfinite(value) for value in (x, y, width, height)):
                raise ValueError(f"Non-finite geometry for flowchart node {node_id!r}.")
            if not 70 <= width <= 420 or not 44 <= height <= 260:
                raise ValueError(f"Flowchart node {node_id!r} has unsupported dimensions.")
            kind = record.get("kind", "process")
            if not isinstance(kind, str) or kind not in NODE_DEFAULTS:
                raise ValueError(f"Unsupported flowchart shape type: {kind!r}.")
            normalized_nodes.append({
                "id": node_id, "text": record.get("text", "Node") if isinstance(record.get("text", "Node"), str) else None,
                "kind": kind, "x": x, "y": y,
                "fill": str(record.get("fill", "#203b5b")),
                "stroke": str(record.get("stroke", "#6f9bc8")),
                "width": width, "height": height,
            })

        normalized_connectors = []
        for record in connectors:
            if not isinstance(record, dict):
                raise ValueError("Flowchart connector records must be objects.")
            source, target = record.get("source"), record.get("target")
            if (not isinstance(source, str) or not isinstance(target, str)
                    or source not in node_ids or target not in node_ids or source == target):
                raise ValueError("Flowchart connector references an invalid node.")
            style = record.get("style", "elbow")
            port = record.get("source_port", "auto")
            if not isinstance(style, str) or style not in ("straight", "elbow", "curved"):
                raise ValueError(f"Unsupported connector style: {style!r}.")
            if not isinstance(port, str) or port not in ("auto", "north", "east", "south", "west"):
                raise ValueError(f"Unsupported connector source port: {port!r}.")
            if not isinstance(record.get("label", ""), str) or not isinstance(record.get("stroke", "#91a9c6"), str):
                raise ValueError("Flowchart connector label and color must be strings.")
            normalized_connectors.append({
                "source": source, "target": target,
                "label": record.get("label", ""), "style": style,
                "stroke": record.get("stroke", "#91a9c6"),
                "source_port": port,
            })
        return normalized_nodes, normalized_connectors

    def load_project_data(self, data):
        """Load a validated flowchart document supplied by a project."""
        nodes, connectors = self._validate_diagram_data(data)
        self.scene.clear()
        self.nodes.clear()
        self.edges.clear()
        by_id = {}
        for record in nodes:
            node = self.add_node(
                record["text"], record["kind"],
                QPointF(record["x"], record["y"]), record["fill"],
                record["stroke"], record["width"], record["height"],
            )
            by_id[record["id"]] = node
        for record in connectors:
            self._connect_pair(
                by_id[record["source"]], by_id[record["target"]],
                record["label"], record["style"], record["stroke"],
                record["source_port"],
            )
        self.current_path = None
        self.scene.clearSelection()
        self.fit_all()
        self.inspect_item(None)
        self._record_history()

    def save_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Flowdesk diagram", self.current_path or "Untitled.fdflow",
                                               "Flowdesk diagram (*.fdflow);;JSON (*.json)")
        if not path: return
        try:
            Path(path).write_text(json.dumps(self._serialize(), indent=2), encoding="utf-8")
            self.current_path = path
            self.canvas_hint.setText("SAVED  •  " + Path(path).name)
        except OSError as error:
            QMessageBox.warning(self, "Save failed", str(error))

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Flowdesk diagram", "",
            "Flowdesk diagram (*.fdflow *.json);;All files (*)"
        )
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            # Validation happens before the current canvas is replaced.
            self.load_project_data(data)
            self.current_path = path
            self.canvas_hint.setText("OPENED  •  " + Path(path).name)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError, KeyError) as error:
            QMessageBox.warning(self, "Could not open diagram", str(error))

    def export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export diagram", "", "PNG image (*.png)")
        if not path: return
        bounds = self.scene.itemsBoundingRect().adjusted(-55, -55, 55, 55)
        if bounds.isEmpty(): return
        scale = min(2.0, 2400/max(bounds.width(), bounds.height(), 1))
        image = QImage(max(1, int(bounds.width()*scale)), max(1, int(bounds.height()*scale)),
                       QImage.Format.Format_ARGB32)
        image.fill(color(BG))
        painter = QPainter(image); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.scene.render(painter, QRectF(0, 0, image.width(), image.height()), bounds)
        painter.end()
        if not image.save(path):
            QMessageBox.warning(self, "Export failed", "Could not write the PNG file.")

    def _record_history(self):
        if not hasattr(self, "_history"): return
        snapshot = self._serialize()
        if self._history_index >= 0 and self._history[self._history_index] == snapshot: return
        del self._history[self._history_index+1:]
        self._history.append(snapshot)
        if len(self._history) > 80: self._history.pop(0)
        self._history_index = len(self._history)-1
        self._persist_resource(snapshot)

    def _persist_resource(self, snapshot=None):
        if self.db is None or not self._ready_for_persistence:
            return
        data = snapshot if snapshot is not None else self._serialize()
        content = json.dumps(data, ensure_ascii=False)
        existing = self.db.get_resource(self.resource_id)
        if existing:
            self.db.update_resource(self.resource_id, "Flowchart Workspace", content)
        else:
            self.db.create_resource(self.resource_id, "flowchart", "Flowchart Workspace", content)
        if hasattr(self, "links_panel"):
            self.links_panel.refresh()

    def _restore_snapshot(self, data):
        self.scene.clear(); self.nodes.clear(); self.edges.clear()
        by_id = {}
        for record in data["nodes"]:
            node = self.add_node(record["text"], record["kind"], QPointF(record["x"], record["y"]),
                                 record["fill"], record["stroke"], record["width"], record["height"])
            by_id[record["id"]] = node
        for record in data["connectors"]:
            if record["source"] in by_id and record["target"] in by_id:
                self._connect_pair(by_id[record["source"]], by_id[record["target"]],
                                   record["label"], record["style"], record["stroke"], record.get("source_port", "auto"))
        self.scene.clearSelection(); self.inspect_item(None)
        self._persist_resource(data)

    def undo(self):
        if self._history_index > 0:
            self._history_index -= 1
            self._restore_snapshot(self._history[self._history_index])

    def redo(self):
        if self._history_index < len(self._history)-1:
            self._history_index += 1
            self._restore_snapshot(self._history[self._history_index])
