from math import isfinite
from PyQt5.QtCore import *
from PyQt5.QtWidgets import *

class TextBox(QWidget):

    def __init__(self):
        super(TextBox, self).__init__()
        self.setGeometry(800, 300, 200, 100)
        self.setWindowTitle("MyGLDrawer")
        self.r_value = 1.0
        self.okClicked = False
        self.r = QLabel("Insira o  valor do raio:")

        self.boxR = QLineEdit() 

        self.b1 = QPushButton("Confirmar")
        
        self.vbox = QVBoxLayout()

        self.vbox.addWidget(self.r)
        self.vbox.addWidget(self.boxR)
        self.vbox.addWidget(self.b1)

        self.setLayout(self.vbox)

        self.boxR.setText(str(self.r_value))
        self.b1.clicked.connect(self.onConfClicked)
    
    def onConfClicked(self):
        try:
            radius = float(self.boxR.text())
        except ValueError:
            radius = 0.0

        if not isfinite(radius) or radius <= 0:
            QMessageBox.warning(self, "Raio inválido", "Informe um número finito maior que zero.")
            self.boxR.setFocus()
            self.boxR.selectAll()
            return

        self.r_value = radius
        self.okClicked = True
        self.boxR.setText(str(self.r_value))
        self.close()
        

