"""GUI entry point for the Windows bundle."""
import ctypes
import os
from pathlib import Path
import sys
import traceback


def launch():
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("com.infodatek.printpenguin")
    from printpenguin.__main__ import main
    return main()


if __name__ == "__main__":
    try:
        raise SystemExit(launch())
    except Exception:
        if "--selftest" in sys.argv and os.environ.get("PRINTPENGUIN_TEST_LOG"):
            Path(os.environ["PRINTPENGUIN_TEST_LOG"]).write_text(traceback.format_exc(), encoding="utf-8")
            raise SystemExit(1)
        raise
