"""GUI entry point for the Windows bundle."""
import ctypes
import os
from pathlib import Path
import sys
import traceback


def launch():
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("com.infodatek.printerpenguin")
    from printerpenguin.__main__ import main
    return main()


if __name__ == "__main__":
    try:
        raise SystemExit(launch())
    except Exception:
        if "--selftest" in sys.argv and os.environ.get("PRINTERPENGUIN_TEST_LOG"):
            Path(os.environ["PRINTERPENGUIN_TEST_LOG"]).write_text(traceback.format_exc(), encoding="utf-8")
            raise SystemExit(1)
        raise
