"""Start the unmodified academic Qt window on a dedicated virtual display."""

import os
from math import ceil, isfinite
from pathlib import Path
import subprocess
import sys

from OpenGL.GL import GL_RENDERER, glGetString
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QEvent, QObject, Qt, QTimer
from PyQt5.QtWidgets import QAction, QApplication, QMessageBox, QToolBar


project = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(project))
os.chdir(project)
from mywindow import MyWindow

app = QApplication(["Modelador Geométrico"])
window = MyWindow()
window.setGeometry(0, 0, 960, 680)
window.setStyleSheet("background-color: #1E1E1E; color: #FFFFFF; font-size: 16px;")
for action in window.findChildren(QAction):
    icon = {"particulas": "radius.png", "saveJson": "json.png"}.get(action.text())
    if icon:
        action.setIcon(QIcon(str(project / "icons" / icon)))

public_session = os.environ.get("MODELER_PUBLIC_SESSION") == "1"
if public_session:
    class RemotePointerRelease(QObject):
        def eventFilter(self, canvas, event):
            if (event.type() == QEvent.MouseButtonRelease and canvas.m_buttonPressed
                    and not canvas.isPanAllowed):
                # A remote viewer can coalesce motions before delivering the release.
                canvas.m_pt1 = event.pos()
            return False

    pointer_release = RemotePointerRelease(window.canvas)
    window.canvas.installEventFilter(pointer_release)
    original_calc = window.model.calcMesh

    def bounded_mesh(model, step):
        candidates = 0
        if not isfinite(step) or step < 1:
            candidates = 3001
        for patch in model.getPatches() if candidates == 0 else ():
            points = patch.getPoints()
            xs = [point.getX() for point in points]
            ys = [point.getY() for point in points]
            candidates += ceil((max(xs) - min(xs)) / step) * ceil((max(ys) - min(ys)) / step)
            if candidates > 3000:
                break
        if candidates > 3000:
            QTimer.singleShot(0, lambda: QMessageBox.information(window, "Malha", "Use um raio maior nesta sessão online."))
            return
        original_calc(model, step)

    window.model.calcMesh = bounded_mesh
    window.textBox.setParent(window, Qt.Widget)
    window.textBox.hide()
    window.textBox.setStyleSheet("background: #eeeeee; color: #1e1e1e;")
    window.textBox.r_value = 100.0
    window.textBox.boxR.setText("100")
    window.textBox.move(30, 60)
    window.textBox.boxR.returnPressed.connect(window.textBox.onConfClicked)
    window.textBox.boxR.returnPressed.connect(window.canvas.update)
    window.textBox.b1.clicked.connect(window.canvas.update)
    toolbar = window.findChild(QToolBar)
    toolbar.actionTriggered.disconnect(window.tbpressed)

    def handle_action(action):
        if action.text() == "saveJson":
            window.model.saveMesh(600, 7850, 210000000000.0, 0.00004)
        else:
            window.tbpressed(action)
            window.textBox.raise_()
            window.textBox.boxR.setFocus()
            window.textBox.boxR.selectAll()

    toolbar.actionTriggered.connect(handle_action)
window.show()
app.processEvents()
if public_session:
    subprocess.run(["xdotool", "windowfocus", str(int(window.winId()))], check=True)
assert window.canvas.isValid(), "OpenGL context creation failed"
window.canvas.makeCurrent()
print("OpenGL:", glGetString(GL_RENDERER).decode(), flush=True)
sys.exit(app.exec_())
