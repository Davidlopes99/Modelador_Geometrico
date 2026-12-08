"""Start the unmodified academic Qt window on a dedicated virtual display."""

import os
from pathlib import Path
import sys

from OpenGL.GL import GL_RENDERER, glGetString
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QAction, QApplication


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
window.show()
app.processEvents()
assert window.canvas.isValid(), "OpenGL context creation failed"
window.canvas.makeCurrent()
print("OpenGL:", glGetString(GL_RENDERER).decode(), flush=True)
sys.exit(app.exec_())
