import json
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QPushButton, QShortcut, QVBoxLayout, QWidget,
)
from PyQt5.QtGui import QKeySequence

from mycanvas import MyCanvas
from mymodel import MyModel

PRESETS = json.loads((Path(__file__).parent / "docs" / "presets.json").read_text(encoding="utf-8"))

STYLE = """
QWidget { background: #101923; color: #e9f4fb; font: 10pt 'Segoe UI'; }
QFrame#panel { background: #182431; border: 1px solid #304456; border-radius: 11px; }
QFrame#panel QLabel, QFrame#panel QCheckBox { background: transparent; }
QLabel#title { font-size: 21pt; font-weight: 650; color: #f3f9fc; }
QLabel#section { font-size: 12pt; font-weight: 650; }
QLabel#muted { color: #b3c5d4; }
QLabel#error { color: #ffb1a6; }
QLabel#metric { color: #93f4c7; font-size: 11pt; font-weight: 600; }
QPushButton, QComboBox, QLineEdit { border: 1px solid #536b7d; border-radius: 6px; padding: 6px 9px; }
QPushButton:hover, QPushButton:checked { background: #284252; }
QPushButton:focus, QComboBox:focus, QLineEdit:focus { border: 2px solid #a5e8fa; }
QPushButton#primary { background: #a1efd4; color: #112523; border: none; font-weight: 650; }
QPushButton#primary:hover { background: #cbfae9; }
QPushButton:disabled { color: #a3b3c4; border-color: #354756; }
QComboBox QAbstractItemView { background: #182431; selection-background-color: #2e5063; }
"""


class MyWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Modelador Geométrico")
        self.resize(1040, 710)
        self.setStyleSheet(STYLE)

        self.model = MyModel()
        self.canvas = MyCanvas(self.model)
        self.canvas.geometryChanged.connect(self.geometry_changed)
        self.canvas.geometryError.connect(lambda message: self.tell(message, True))
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(20, 15, 20, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        heading = self.label("Modelador Geométrico", "title")
        header.addWidget(heading)
        header.addStretch()
        header.addWidget(self.label("UFF  /  PROGRAMAÇÃO CIENTÍFICA", "muted"))
        layout.addLayout(header)
        layout.addWidget(self.label("Desenhe um contorno, gere a malha e inspecione as ligações entre os nós.", "muted"))
        workspace = QHBoxLayout()
        layout.addLayout(workspace, 1)

        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(250)
        controls = QVBoxLayout(panel)
        controls.setContentsMargins(14, 14, 14, 14)
        controls.setSpacing(8)
        workspace.addWidget(panel)
        workspace.addWidget(self.canvas, 1)

        controls.addWidget(self.label("Contorno", "section"))
        self.presets = QComboBox()
        self.presets.setAccessibleName("Geometria de exemplo")
        for key, label in (("rectangle","Retângulo"), ("concave","Polígono côncavo"),
                           ("triangle","Triângulo"), ("split","Retângulo dividido")):
            self.presets.addItem(label, key)
        controls.addWidget(self.presets)
        controls.addWidget(self.button("Carregar exemplo", self.load_example))
        controls.addWidget(self.button("Limpar desenho", lambda: self.canvas.replace_outline([])))
        undo = QHBoxLayout()
        undo.addWidget(self.button("Desfazer", lambda: self.edit("undo")))
        undo.addWidget(self.button("Refazer", lambda: self.edit("redo")))
        controls.addLayout(undo)

        controls.addSpacing(6)
        controls.addWidget(self.label("Malha", "section"))
        self.spacing = QLineEdit("0.5")
        self.spacing.setAccessibleName("Passo da malha")
        self.spacing.setToolTip("Distância entre posições vizinhas da grade. Aceita ponto ou vírgula decimal.")
        self.spacing.returnPressed.connect(self.generate)
        spacing_label = self.label("Passo da grade")
        spacing_label.setBuddy(self.spacing)
        controls.addWidget(spacing_label)
        controls.addWidget(self.spacing)
        controls.addWidget(self.label("Passos menores geram mais nós.", "muted"))
        generate = self.button("Gerar malha", self.generate)
        generate.setObjectName("primary")
        controls.addWidget(generate)
        self.export_button = self.button("Exportar JSON…", self.export)
        self.export_button.setEnabled(False)
        controls.addWidget(self.export_button)
        mesh = QCheckBox("Exibir nós e ligações")
        mesh.setChecked(True)
        mesh.toggled.connect(self.show_mesh)
        controls.addWidget(mesh)
        controls.addStretch(1)
        self.message = self.label("", "muted")
        self.message.setWordWrap(True)
        controls.addWidget(self.message)

        footer = QHBoxLayout()
        layout.addLayout(footer)
        self.pan = self.button("Mover vista", self.toggle_pan)
        self.pan.setCheckable(True)
        footer.addWidget(self.pan)
        footer.addWidget(self.button("Enquadrar", self.canvas.fit))
        footer.addWidget(self.button("Zoom +", lambda: self.canvas.zoom(0.8)))
        footer.addWidget(self.button("Zoom −", lambda: self.canvas.zoom(1.25)))
        footer.addStretch()
        self.stats = self.label("", "metric")
        footer.addWidget(self.stats)
        self.shortcuts = [
            QShortcut(QKeySequence.Undo, self, activated=lambda: self.edit("undo")),
            QShortcut(QKeySequence.Redo, self, activated=lambda: self.edit("redo")),
            QShortcut(QKeySequence("F"), self, activated=self.canvas.fit),
        ]
        self.geometry_changed()

    @staticmethod
    def label(text, style=""):
        label = QLabel(text)
        label.setObjectName(style)
        return label

    def button(self, label, callback):
        button = QPushButton(label)
        button.clicked.connect(callback)
        return button

    def tell(self, message, error=False):
        self.message.setObjectName("error" if error else "muted")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.message.setText(message)

    def update_stats(self):
        regions = len(self.canvas.h_model.getPatches())
        edges = sum(row[0] for row in self.model.connect) // 2
        region_label = "região" if regions == 1 else "regiões"
        self.stats.setText(f"{regions:,} {region_label}   •   {len(self.model.mesh):,} nós   •   {edges:,} ligações")
        self.export_button.setEnabled(bool(self.model.mesh))
        self.canvas.update()

    def geometry_changed(self):
        self.model.clear_mesh()
        self.update_stats()
        self.tell("Arraste para traçar um segmento. Aproxime os extremos para fechar a região.")

    def load_example(self):
        self.canvas.replace_outline(PRESETS[self.presets.currentData()]["rings"])
        self.tell("Exemplo carregado. Ajuste o passo e gere a malha.")

    def edit(self, operation):
        controller = self.canvas.h_controller
        can_edit = controller.undoredo.hasUndo if operation == "undo" else controller.undoredo.hasRedo
        if can_edit():
            getattr(controller, operation)()
            self.geometry_changed()

    def show_mesh(self, visible):
        self.canvas.mesh_visible = visible
        self.canvas.update()

    def toggle_pan(self, checked):
        self.canvas.draw_mode = not checked
        self.canvas.setCursor(Qt.OpenHandCursor if checked else Qt.ArrowCursor)

    def generate(self):
        if not self.canvas.h_model.getPatches():
            self.tell("Feche um contorno ou carregue um exemplo antes de gerar.", True)
            return
        try:
            spacing = float(self.spacing.text().strip().replace(",", "."))
            self.model.calcMesh(self.canvas.h_model, spacing)
        except ValueError:
            self.tell("Use um passo finito maior que zero e uma grade de até 100.000 posições.", True)
            return
        self.update_stats()
        self.tell("Malha gerada. Use o botão direito para mover e a roda para ampliar."
                  if self.model.mesh else "Nenhum nó nesta grade. Tente usar um passo menor.")

    def export(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Exportar malha", "input.json", "JSON (*.json)")
        if filename:
            self.export_to(Path(filename).with_suffix(".json") if not Path(filename).suffix else filename)

    def export_to(self, filename):
        try:
            self.model.saveMesh(path=filename)
        except (ValueError, OSError):
            self.tell("Não foi possível gravar o JSON. Confira a malha e a pasta de destino.", True)
            return False
        self.tell(f"Malha exportada para {Path(filename).name}.")
        return True
