"""Register this copy of PrinterPenguin in the current user's application menu."""
import argparse
from importlib.util import find_spec
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent
MARKER = "X-PrinterPenguin-Launcher=true"


def desktop_path(path):
    value = str(path)
    if any(c in value for c in "\r\n\t"):
        raise ValueError("Gebruik een mapnaam zonder tabs of regeleinden.")
    return value.replace("\\", "\\\\")


def desktop_entry():
    # Keep the interpreter from the active virtual environment, including symlinks.
    python = str(sys.executable).replace("%", "%%")
    for character in ('\\', '"', '$', '`'):
        python = python.replace(character, "\\" + character)
    icon = ROOT / "icons/512-apps-com.infodatek.printerpenguin.png"
    return f"""[Desktop Entry]
Type=Application
Name=PrinterPenguin
GenericName=Network printers
GenericName[nl]=Netwerkprinters
Comment=View network printer status, supplies and alerts
Comment[nl]=Bekijk de status, verbruiksartikelen en meldingen van netwerkprinters
Exec="{desktop_path(python)}" -B -m printerpenguin
Path={desktop_path(ROOT)}
Icon={desktop_path(icon)}
Terminal=false
Categories=Qt;KDE;Network;
Keywords=printer;ink;toner;snmp;ipp;
Keywords[nl]=printer;inkt;toner;snmp;ipp;
StartupNotify=true
{MARKER}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remove", action="store_true", help="Verwijder de menustarter.")
    args = parser.parse_args()
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    target = data / "applications/PrinterPenguin.desktop"
    if target.is_symlink() or (target.exists() and MARKER not in target.read_text().splitlines()):
        parser.error(f"Er bestaat al een andere starter op {target}.")
    if args.remove:
        target.unlink(missing_ok=True)
        print(f"Menustarter verwijderd uit {target.parent}")
        return
    if sys.version_info < (3, 11) or find_spec("PySide6") is None or not shutil.which("ip"):
        parser.error("Python 3.11 of nieuwer, PySide6 en iproute2 zijn nodig. Zie README.md.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(desktop_entry(), encoding="utf-8")
    print(f"Menustarter geïnstalleerd in {target.parent}")
    print(f"Laat de programmamap op deze plek staan ({ROOT}).")


if __name__ == "__main__":
    main()
