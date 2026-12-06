import sys

from PyQt5.QtWidgets import QApplication

from mywindow import MyWindow


def main():
    app = QApplication(sys.argv[:1])
    window = MyWindow()
    window.show()
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-test":
        from desktop_smoke import schedule_smoke
        schedule_smoke(app, window, sys.argv[2])
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
