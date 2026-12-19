import argparse
from pathlib import Path
import sys

from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QStyleFactory

from . import __version__
from .window import Window


def application_icon():
    directory = Path(__file__).resolve().parents[1] / "icons"
    icon = QIcon()
    for size in (16, 22, 24, 32, 48, 64, 128, 256, 512):
        icon.addFile(str(directory / f"{size}-apps-com.infodatek.printerpenguin.png"))
    return icon


def application():
    app = QApplication([sys.argv[0]])
    app.setApplicationName("PrinterPenguin")
    app.setApplicationVersion(__version__)
    # A launcher in the project directory isn't registered with the desktop portal.
    if QStandardPaths.locate(QStandardPaths.StandardLocation.ApplicationsLocation,
                             "PrinterPenguin.desktop"):
        app.setDesktopFileName("PrinterPenguin")
    if sys.platform != "win32" and not QIcon.themeName():
        QIcon.setThemeSearchPaths(QIcon.themeSearchPaths() + ["/usr/share/icons"])
        QIcon.setThemeName("breeze")
    if app.style().objectName().lower() == "fusion" and "Breeze" in QStyleFactory.keys():
        app.setStyle("Breeze")
    app.setWindowIcon(application_icon())
    return app


def main():
    parser = argparse.ArgumentParser(description="Overzicht van lokale netwerkprinters")
    parser.add_argument("--selftest", action="store_true", help="Controleer de installatie zonder printers te benaderen")
    parser.add_argument("--demo", action="store_true", help="Toon voorbeeldgegevens zonder netwerkverkeer")
    options = parser.parse_args()
    app = application()
    if options.selftest:
        from .selftest import check_installation
        return check_installation(app)
    if options.demo:
        from .demo import examples
        window = Window(examples())
    else:
        window = Window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
