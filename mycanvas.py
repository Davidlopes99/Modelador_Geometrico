from math import isfinite

from OpenGL.GL import (
    GL_COLOR_BUFFER_BIT, GL_LINES, GL_LINE_SMOOTH, GL_LINE_STRIP,
    GL_MODELVIEW, GL_POINTS, GL_PROJECTION, GL_TRIANGLES,
    glBegin, glClear, glClearColor, glColor3f, glEnable, glEnd, glLineWidth,
    glLoadIdentity, glMatrixMode, glOrtho, glPointSize, glVertex2d, glViewport,
)
from PyQt5 import QtCore, QtOpenGL

from compgeom.tesselation import Tesselation
from geometry.point import Point
from geometry.segments.line import Line
from he.hecontroller import HeController
from he.hemodel import HeModel


class MyCanvas(QtOpenGL.QGLWidget):
    geometryChanged = QtCore.pyqtSignal()
    geometryError = QtCore.pyqtSignal(str)

    def __init__(self, model):
        super().__init__()
        self.model = model
        self.h_model = HeModel()
        self.h_controller = HeController(self.h_model)
        self.center = QtCore.QPointF(0, 0)
        self.world_height = 14.0
        self.draw_mode = True
        self.mesh_visible = True
        self.start = self.current = None
        self.drag_button = None
        self.snapped_start = None
        self.setMinimumSize(260, 240)
        self.setAccessibleName("Área de desenho OpenGL")

    def initializeGL(self):
        glClearColor(.035, .064, .092, 1)
        glEnable(GL_LINE_SMOOTH)

    def resizeGL(self, width, height):
        scale = self.devicePixelRatioF()
        glViewport(0, 0, round(width * scale), round(height * scale))

    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT)
        width, height = max(1, self.width()), max(1, self.height())
        half_y = self.world_height / 2
        half_x = half_y * width / height
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        x, y = self.center.x(), self.center.y()
        glOrtho(x - half_x, x + half_x, y - half_y, y + half_y, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        # A grid at a power-of-ten scale stays useful at any zoom.
        exponent = len(str(int(self.world_height))) - 1 if self.world_height >= 1 else 0
        spacing = max(0.1, 10 ** exponent / 2)
        glColor3f(.10, .18, .25)
        glBegin(GL_LINES)
        for i in range(int((x - half_x) / spacing) - 1, int((x + half_x) / spacing) + 2):
            glVertex2d(i * spacing, y - half_y)
            glVertex2d(i * spacing, y + half_y)
        for j in range(int((y - half_y) / spacing) - 1, int((y + half_y) / spacing) + 2):
            glVertex2d(x - half_x, j * spacing)
            glVertex2d(x + half_x, j * spacing)
        glEnd()

        for patch in self.h_model.getPatches():
            points = patch.getPoints()
            if len(points) < 3 or patch.boundaryHole():
                continue
            glColor3f(.075, .23, .31)
            glBegin(GL_TRIANGLES)
            for triangle in Tesselation.tessellate(points):
                for index in triangle:
                    glVertex2d(points[index].getX(), points[index].getY())
            glEnd()

        glColor3f(.35, .83, .96)
        glLineWidth(2)
        for segment in self.h_model.getSegments():
            glBegin(GL_LINE_STRIP)
            for point in segment.getPointsToDraw():
                glVertex2d(point.getX(), point.getY())
            glEnd()
        glLineWidth(1)

        if self.mesh_visible:
            points = self.model.getMesh()
            glColor3f(.31, .52, .59)
            glBegin(GL_LINES)
            for index, row in enumerate(self.model.connect, start=1):
                for neighbor in row[1:1 + row[0]]:
                    if neighbor > index:
                        glVertex2d(*points[index - 1][:2])
                        glVertex2d(*points[neighbor - 1][:2])
            glEnd()
            glColor3f(.57, .97, .79)
            glPointSize(4)
            glBegin(GL_POINTS)
            for point in points:
                glVertex2d(*point[:2])
            glEnd()

        if self.start is not None and self.drag_button == QtCore.Qt.LeftButton and self.draw_mode:
            glColor3f(1, .77, .42)
            glBegin(GL_LINES)
            glVertex2d(self.snapped_start.x(), self.snapped_start.y())
            end = self.snap(self.to_world(self.current))
            glVertex2d(end.x(), end.y())
            glEnd()

    def to_world(self, point):
        unit = self.world_height / max(1, self.height())
        return self.center + QtCore.QPointF(
            (point.x() - self.width() / 2) * unit,
            (self.height() / 2 - point.y()) * unit,
        )

    def snap(self, point):
        tolerance = 9 * self.world_height / max(1, self.height())
        if not self.h_model.isEmpty():
            hit, x, y = self.h_model.snapToPoint(point.x(), point.y(), tolerance)
            if hit:
                return QtCore.QPointF(x, y)
        return point

    def fit(self):
        if self.h_model.isEmpty():
            self.center, self.world_height = QtCore.QPointF(0, 0), 14.0
        else:
            left, right, bottom, top = self.h_model.getBoundBox()
            self.center = QtCore.QPointF((left + right) / 2, (bottom + top) / 2)
            self.world_height = max(top - bottom, (right - left) * self.height() / max(1, self.width()), 0.1) * 1.25
        self.update()

    def zoom(self, factor, around=None):
        before = self.to_world(around) if around is not None else self.center
        target = self.world_height * factor
        if isfinite(target):
            self.world_height = max(0.01, min(100_000, target))
        if around is not None:
            self.center += before - self.to_world(around)
        self.update()

    def wheelEvent(self, event):
        self.zoom(1.12 ** (-event.angleDelta().y() / 120), event.pos())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() in (QtCore.Qt.LeftButton, QtCore.Qt.RightButton):
            self.start = self.current = event.pos()
            self.drag_button = event.button()
            self.snapped_start = self.snap(self.to_world(self.start))

    def mouseMoveEvent(self, event):
        if self.current is None:
            return
        if not self.draw_mode or self.drag_button == QtCore.Qt.RightButton:
            self.center += self.to_world(self.current) - self.to_world(event.pos())
        self.current = event.pos()
        self.update()

    def mouseReleaseEvent(self, event):
        if self.start is None or event.button() != self.drag_button:
            return
        if not self.draw_mode or self.drag_button == QtCore.Qt.RightButton:
            self.center += self.to_world(self.current) - self.to_world(event.pos())
        elif self.drag_button == QtCore.Qt.LeftButton:
            p0, p1 = self.snapped_start, self.snap(self.to_world(event.pos()))
            if p0 != p1:
                try:
                    self.add_segment((p0.x(), p0.y()), (p1.x(), p1.y()))
                except ValueError:
                    self.geometryError.emit("Não foi possível inserir esse segmento. Tente um traçado mais longo.")
                else:
                    self.geometryChanged.emit()
        self.start = self.current = self.drag_button = self.snapped_start = None
        self.update()

    def add_segment(self, start, end):
        self.h_controller.insertSegment(Line(Point(*start), Point(*end)), .0001)

    def replace_outline(self, rings):
        self.h_model = HeModel()
        self.h_controller = HeController(self.h_model)
        for ring in rings:
            for start, end in zip(ring, ring[1:] + ring[:1]):
                self.add_segment(start, end)
        self.geometryChanged.emit()
        self.fit()
