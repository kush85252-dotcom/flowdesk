"""Interactive Flowchart Studio with editable nodes and project export."""
import json
from pathlib import Path
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QBrush, QPainter, QPen, QPolygonF, QImage
from PySide6.QtWidgets import (
    QGraphicsItem, QGraphicsScene, QGraphicsView, QVBoxLayout, QHBoxLayout,
    QWidget, QPushButton, QInputDialog, QFileDialog, QMessageBox,
)


class FlowNode(QGraphicsItem):
    WIDTH, HEIGHT = 180, 76

    def __init__(self, text, kind="process"):
        super().__init__()
        self.text, self.kind = text, kind
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
                      QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setZValue(1)

    def boundingRect(self):
        return QRectF(-self.WIDTH / 2, -self.HEIGHT / 2, self.WIDTH, self.HEIGHT)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        selected = self.isSelected()
        painter.setPen(QPen(QColor("#83b7ff") if selected else QColor("#536f91"), 2))
        painter.setBrush(QBrush(QColor("#29486b") if selected else QColor("#1c3049")))
        rect = self.boundingRect()
        if self.kind == "decision":
            painter.drawPolygon(QPolygonF([
                QPointF(0, -self.HEIGHT / 2), QPointF(self.WIDTH / 2, 0),
                QPointF(0, self.HEIGHT / 2), QPointF(-self.WIDTH / 2, 0)]))
        elif self.kind == "terminator":
            painter.drawRoundedRect(rect, 34, 34)
        elif self.kind == "input":
            painter.drawPolygon(QPolygonF([
                QPointF(-self.WIDTH/2+20,-self.HEIGHT/2), QPointF(self.WIDTH/2,-self.HEIGHT/2),
                QPointF(self.WIDTH/2-20,self.HEIGHT/2), QPointF(-self.WIDTH/2,self.HEIGHT/2)]))
        else:
            painter.drawRoundedRect(rect, 12, 12)
        painter.setPen(QPen(QColor("#f1f6ff")))
        painter.drawText(rect.adjusted(18, 10, -18, -10),
                         Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.text)

    def mouseDoubleClickEvent(self, event):
        text, ok = QInputDialog.getText(None, "Edit flowchart node", "Node label:", text=self.text)
        if ok and text.strip():
            self.text = text.strip()
            self.update()
        super().mouseDoubleClickEvent(event)


class FlowchartView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QColor("#101a28"))
        self.setFrameShape(QGraphicsView.Shape.NoFrame)

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QColor("#101a28"))
        painter.setPen(QPen(QColor("#1c2a3c"), 1))
        grid = 24
        left = int(rect.left()) - int(rect.left()) % grid
        top = int(rect.top()) - int(rect.top()) % grid
        x = left
        while x < rect.right():
            painter.drawLine(x, rect.top(), x, rect.bottom())
            x += grid
        y = top
        while y < rect.bottom():
            painter.drawLine(rect.left(), y, rect.right(), y)
            y += grid

    def wheelEvent(self, event):
        factor = 1.12 if event.angleDelta().y() > 0 else 1 / 1.12
        self.scale(factor, factor)


class FlowchartStudio(QWidget):
    def __init__(self):
        super().__init__()
        self._next_node = 1
        self.scene = QGraphicsScene(self)
        self.scene.setSceneRect(-1600, -1200, 3200, 2400)
        self.view = FlowchartView(self.scene)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        toolbar = QHBoxLayout()
        for label, callback in [
            ("＋ Process", self.add_process), ("◇ Decision", self.add_decision),
            ("↔ Input / Output", self.add_input), ("● Start / End", self.add_terminator),
            ("Edit label", self.edit_selected), ("Delete", self.delete_selected),
        ]:
            b = QPushButton(label)
            b.setObjectName("Primary" if label == "＋ Process" else "Secondary")
            b.clicked.connect(callback)
            toolbar.addWidget(b)
        toolbar.addStretch()
        for label, callback in [
            ("−", lambda: self.view.scale(1/1.12, 1/1.12)),
            ("＋", lambda: self.view.scale(1.12, 1.12)),
            ("Fit", self.fit_all), ("Open", self.open_file),
            ("Save", self.save_file), ("Export PNG", self.export_png),
        ]:
            b = QPushButton(label)
            b.setObjectName("Secondary")
            b.clicked.connect(callback)
            toolbar.addWidget(b)
        layout.addLayout(toolbar)
        layout.addWidget(self.view, 1)
        self.add_node("Start", "terminator", QPointF(0, -150))

    def add_process(self):
        self.add_node("Process", "process")

    def add_decision(self):
        self.add_node("Decision?", "decision")

    def add_input(self):
        self.add_node("Input / Output", "input")

    def add_terminator(self):
        self.add_node("Start / End", "terminator")

    def add_node(self, text, kind="process", position=None):
        node = FlowNode(text, kind)
        self.scene.addItem(node)
        if position is None:
            position = QPointF(((self._next_node - 1) % 3) * 230 - 230,
                               ((self._next_node - 1) // 3) * 130)
        node.setPos(position)
        self._next_node += 1
        node.setSelected(True)

    def edit_selected(self):
        selected = [item for item in self.scene.selectedItems() if isinstance(item, FlowNode)]
        if not selected:
            return
        node = selected[0]
        text, ok = QInputDialog.getText(self, "Edit node", "Node label:", text=node.text)
        if ok and text.strip():
            node.text = text.strip()
            node.update()

    def delete_selected(self):
        for item in self.scene.selectedItems():
            self.scene.removeItem(item)

    def fit_all(self):
        items = self.scene.items()
        if items:
            self.view.fitInView(self.scene.itemsBoundingRect().adjusted(-100, -100, 100, 100),
                                Qt.AspectRatioMode.KeepAspectRatio)

    def save_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save flowchart", "", "Flowdesk flowchart (*.fdflow);;JSON (*.json)")
        if not path:
            return
        data = [{"text": item.text, "kind": item.kind, "x": item.pos().x(), "y": item.pos().y()}
                for item in self.scene.items() if isinstance(item, FlowNode)]
        try:
            Path(path).write_text(json.dumps({"format": "flowdesk-flowchart", "version": 1, "nodes": data}, indent=2), encoding="utf-8")
        except OSError as error:
            QMessageBox.warning(self, "Save failed", str(error))

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open flowchart", "", "Flowdesk flowchart (*.fdflow *.json);;All files (*)")
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if data.get("format") != "flowdesk-flowchart" or not isinstance(data.get("nodes"), list):
                raise ValueError("This is not a supported Flowdesk flowchart file.")
            self.scene.clear()
            self._next_node = 1
            for node in data["nodes"]:
                self.add_node(str(node.get("text", "Node")), str(node.get("kind", "process")),
                              QPointF(float(node.get("x", 0)), float(node.get("y", 0))))
            self.scene.clearSelection()
            self.fit_all()
        except (OSError, ValueError, TypeError, KeyError) as error:
            QMessageBox.warning(self, "Could not open flowchart", str(error))

    def export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export flowchart image", "", "PNG image (*.png)")
        if not path:
            return
        bounds = self.scene.itemsBoundingRect().adjusted(-50, -50, 50, 50)
        if bounds.isEmpty():
            return
        image = QImage(1800, 1200, QImage.Format.Format_ARGB32)
        image.fill(QColor("#101a28"))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.scene.render(painter, QRectF(0, 0, image.width(), image.height()), bounds)
        painter.end()
        if not image.save(path):
            QMessageBox.warning(self, "Export failed", "Could not write the PNG file.")
