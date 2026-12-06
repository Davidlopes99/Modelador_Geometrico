import json
import os
from pathlib import Path
import tempfile
import traceback

from OpenGL.GL import GL_RENDERER, glGetString
from PyQt5.QtCore import QPoint, Qt, QTimer
from PyQt5.QtGui import QPainter
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QPushButton


def schedule_smoke(app, window, report_name):
    report = Path(report_name).resolve()

    def click(label):
        target = next(button for button in window.findChildren(QPushButton) if button.text() == label)
        assert target.isEnabled(), label
        QTest.mouseClick(target, Qt.LeftButton)
        app.processEvents()

    def capture(name):
        # QWidget capture supplies the controls; the actual OpenGL framebuffer
        # supplies the native child surface that QWidget may omit.
        window.canvas.updateGL()
        frame = window.canvas.grabFrameBuffer()
        assert not frame.isNull() and frame.width() > 200
        assert frame.pixelColor(frame.width() // 2, frame.height() // 2) != frame.pixelColor(0, 0)
        output = window.grab()
        painter = QPainter(output)
        painter.drawImage(window.canvas.geometry().translated(window.canvas.parentWidget().pos()), frame)
        painter.end()
        assert output.save(str(Path(os.environ["MODELER_CAPTURE_DIR"]) / f"Modeler-{name}.png"))

    def run():
        try:
            assert window.canvas.isValid(), "No OpenGL context"
            window.canvas.makeCurrent()
            renderer = glGetString(GL_RENDERER).decode()
            route = {}
            for i in range(window.presets.count()):
                window.presets.setCurrentIndex(i)
                key = window.presets.currentData()
                click("Carregar exemplo")
                window.spacing.setText("0,5")
                click("Gerar malha")
                count = len(window.model.mesh)
                assert count > 10, key
                assert window.export_button.isEnabled()
                route[key] = [count, len(window.canvas.h_model.getPatches())]
                if os.environ.get("MODELER_CAPTURE_DIR") and key in ("rectangle","concave","triangle"):
                    capture(key)

            click("Limpar desenho")
            width, height = window.canvas.width(), window.canvas.height()
            outline = [
                QPoint(width // 4, height // 4), QPoint(width * 3 // 4, height // 4),
                QPoint(width * 3 // 4, height * 3 // 4), QPoint(width // 4, height * 3 // 4),
            ]
            for start, end in zip(outline, outline[1:] + outline[:1]):
                QTest.mousePress(window.canvas, Qt.LeftButton, pos=start)
                QTest.mouseRelease(window.canvas, Qt.LeftButton, pos=end)
            assert len(window.canvas.h_model.getPatches()) == 1
            click("Desfazer")
            assert not window.canvas.h_model.getPatches()
            click("Refazer")
            assert len(window.canvas.h_model.getPatches()) == 1
            click("Gerar malha")
            assert window.model.mesh
            before = window.model.meshDocument()
            for invalid in ("0", "-0.2", "nan", "1e-30"):
                window.spacing.setText(invalid)
                click("Gerar malha")
                assert window.message.objectName() == "error"
                assert window.model.meshDocument() == before

            old_height = window.canvas.world_height
            click("Zoom +")
            assert window.canvas.world_height < old_height
            click("Mover vista")
            center = (window.canvas.center.x(), window.canvas.center.y())
            QTest.mousePress(window.canvas, Qt.LeftButton, pos=outline[0])
            QTest.mouseMove(window.canvas, outline[1], delay=15)
            QTest.mouseRelease(window.canvas, Qt.LeftButton, pos=outline[1])
            assert (window.canvas.center.x(), window.canvas.center.y()) != center, "Pan did not move the camera"
            click("Enquadrar")
            window.resize(650, 620)
            app.processEvents()
            assert window.canvas.width() >= 260
            with tempfile.TemporaryDirectory() as temporary:
                filename = Path(temporary) / "export.json"
                assert window.export_to(filename)
                assert json.loads(filename.read_text(encoding="utf-8")) == before
            assert window.isVisible()
            report.write_text(json.dumps({
                "platform": app.platformName(), "renderer": renderer, "presets": route,
                "checks": ["drawing","undo","redo","zoom","pan","fit","resize","invalid spacing","JSON export"]
            }, indent=2), encoding="utf-8")
        except Exception:
            report.write_text(traceback.format_exc(), encoding="utf-8")
            app.exit(1)
        else:
            app.exit(0)

    QTimer.singleShot(450, run)
