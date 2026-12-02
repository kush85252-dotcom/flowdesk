"""Initial interactive Flowchart Studio canvas."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QBrush, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QGraphicsItem, QGraphicsScene, QGraphicsView, QVBoxLayout, QWidget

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
        painter.setPen(QPen(QColor("#72a7ff") if self.isSelected() else QColor("#536783"), 2))
        painter.setBrush(QBrush(QColor("#26364c")))
        rect = self.boundingRect()
        if self.kind == "decision":
            painter.drawPolygon(QPolygonF([
                QPointF(0, -self.HEIGHT / 2), QPointF(self.WIDTH / 2, 0),
                QPointF(0, self.HEIGHT / 2), QPointF(-self.WIDTH / 2, 0)]))
        else:
            painter.drawRoundedRect(rect, 12, 12)
        painter.setPen(QPen(QColor("#f1f5fb")))
        painter.drawText(rect.adjusted(18, 10, -18, -10),
                         Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                         self.text)

class FlowchartView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QColor("#151d29"))
        self.setFrameShape(QGraphicsView.Shape.NoFrame)

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QColor("#151d29"))
        painter.setPen(QPen(QColor("#222e3d"), 1))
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
        self.scene.setSceneRect(-1200, -900, 2400, 1800)
        self.view = FlowchartView(self.scene)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        self.add_node("Start", "process", QPointF(0, -150))

    def add_process(self):
        self.add_node("Process", "process")

    def add_decision(self):
        self.add_node("Decision", "decision")

    def add_node(self, text, kind="process", position=None):
        node = FlowNode(text, kind)
        self.scene.addItem(node)
        if position is None:
            position = QPointF(((self._next_node - 1) % 3) * 230 - 230,
                               ((self._next_node - 1) // 3) * 130)
        node.setPos(position)
        self._next_node += 1

    def delete_selected(self):
        for item in self.scene.selectedItems():
            self.scene.removeItem(item)
