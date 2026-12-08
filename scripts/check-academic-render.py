"""Drive the academic snapshot using its own Qt events and OpenGL framebuffer."""

import argparse
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from OpenGL.GL import GL_RENDERER, GL_VERSION, glGetString
from PyQt5.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt5.QtGui import QMouseEvent, QPainter
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication


def run(project, output):
    sys.path.insert(0, str(project))
    os.chdir(project)
    from mywindow import MyWindow

    output.mkdir(parents=True, exist_ok=True)
    app = QApplication(["Modelador Geométrico"])
    window = MyWindow()
    window.setGeometry(100, 100, 800, 600)
    window.setStyleSheet("background-color: #1E1E1E; color: #FFFFFF; font-size: 16px;")
    window.show()
    QTest.qWait(250)
    canvas = window.canvas
    assert canvas.isValid(), "The academic snapshot requires a desktop OpenGL context"
    canvas.makeCurrent()
    renderer = glGetString(GL_RENDERER).decode()
    version = glGetString(GL_VERSION).decode()

    if app.platformName() == "xcb":
        from PyQt5.QtGui import QIcon
        from PyQt5.QtWidgets import QAction
        for action in window.findChildren(QAction):
            icon = {"particulas": "radius.png", "saveJson": "json.png"}.get(action.text())
            if icon:
                action.setIcon(QIcon(str(project / "icons" / icon)))

    corners = [QPoint(150, 115), QPoint(590, 115), QPoint(520, 425), QPoint(330, 340), QPoint(170, 425)]
    for start, end in zip(corners, corners[1:] + corners[:1]):
        QTest.mousePress(canvas, Qt.LeftButton, pos=start)
        move = QMouseEvent(QEvent.MouseMove, QPointF(end), Qt.NoButton, Qt.LeftButton, Qt.NoModifier)
        QApplication.sendEvent(canvas, move)
        QTest.mouseRelease(canvas, Qt.LeftButton, pos=end)
    assert len(canvas.h_model.getSegments()) == 5
    assert len(canvas.h_model.getPatches()) == 1

    density = []
    # The historical viewport spans thousands of world units before the first edit.
    # Use realistic radii for that scale to keep its quadratic neighbor lookup bounded.
    for spacing in (100.0, 50.0, 25.0):
        window.textBox.boxR.setText(str(spacing))
        QTest.mouseClick(window.textBox.b1, Qt.LeftButton)
        start = perf_counter()
        canvas.updateGL()
        app.processEvents()
        density.append({"spacing": spacing, "nodes": len(window.model.mesh), "ms": round((perf_counter() - start) * 1000, 2)})
    assert 0 < density[0]["nodes"] < density[1]["nodes"] < density[2]["nodes"]
    assert len(window.model.connect) == len(window.model.mesh)
    window.resize(820, 600)
    app.processEvents()
    canvas.updateGL()
    framebuffer = canvas.grabFrameBuffer()
    assert not framebuffer.isNull() and framebuffer.width() > 700
    assert framebuffer.pixelColor(0, 0) != framebuffer.pixelColor(framebuffer.width() // 2, framebuffer.height() // 2)
    shot = window.grab()
    painter = QPainter(shot)
    painter.drawImage(canvas.mapTo(window, QPoint(0, 0)), framebuffer)
    painter.end()
    assert shot.save(str(output / "modelador-academico.png"))

    window.model.saveMesh(600, 7850, 210000000000.0, 0.00004)
    export_path = project / "input.json"
    export = json.loads(export_path.read_text(encoding="utf-8"))
    assert len(export["coords"]) == len(export["connection_map"]) == density[-1]["nodes"]
    (output / "academic.json").write_text(json.dumps({
        "platform": app.platformName(), "renderer": renderer, "opengl": version,
        "segments": 5, "faces": 1, "density": density,
    }, indent=2), encoding="utf-8")
    window.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.project.resolve(), args.output.resolve())
