"""Smoke test for installed packages. Never scan the build runner's network."""
from . import __version__, discovery, ipp
from .about import AboutDialog
from .demo import examples
from .i18n import Language
from .window import Window
from .testpage import pdf


def check_installation(app):
    # Exercise the actual platform adapter API and bundled TLS libraries.
    for net in discovery.interfaces():
        net.scope()
    ipp.tls_context()
    if app.windowIcon().pixmap(96, 96).isNull():
        raise RuntimeError("Missing application icon")
    printers = examples()
    window = Window(printers)
    window.show()
    try:
        for i, count in enumerate((7, 17, 3)):
            window.tabs.setCurrentIndex(i)
            app.processEvents()
            if window.views[i].topLevelItemCount() != count:
                raise RuntimeError(f"Incorrect row count on tab {i}")
        window.tabs.setCurrentIndex(0)
        window.search.setText("192.0.2.11")
        if window.current is None or window.current.url != "http://192.0.2.11/":
            raise RuntimeError("Printer selection or URL failed")
        dialog = AboutDialog(window)
        if __version__ not in dialog.description.text() or dialog.mascot.pixmap().isNull():
            raise RuntimeError("Incorrect version or missing icon")
        dialog.close()
        if not pdf(window.current, window.lang).startswith(b"%PDF-"):
            raise RuntimeError("Could not render a test page")
        window.help()
        manual = window.manual
        for code in ("nl", "en"):
            manual.reload(Language(code))
            manual.search.setText("SNMP")
            manual.find()
            if len(manual.positions) < 8 or manual.browser.textCursor().selectedText() != "SNMP":
                raise RuntimeError(f"Manual missing or not searchable: {code}")
        manual.close()
    finally:
        window.close()
    return 0
