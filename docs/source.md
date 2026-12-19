# Running PrinterPenguin from source

[Back to the project page](../README.en.md)

You can also run PrinterPenguin from source on Linux.
You need Python 3.11 or later, PySide6 and the `ip` command from iproute2.

1. [Download the ZIP file](https://github.com/rene-timmermans/PrinterPenguin/archive/refs/heads/main.zip)
   and extract it to a folder you want to keep.
2. Open a terminal in the extracted folder containing `install.py`.
3. Run `python3 install.py`, then open **PrinterPenguin** from the applications menu.

The launcher points to the extracted folder and uses the Python environment that created it.
Creating the launcher requires no administrator privileges.

| Task | Command in the application folder |
| --- | --- |
| Try fictional printers without network traffic | `sh printerpenguin.sh --demo` |
| Run without creating a menu entry | `sh printerpenguin.sh` |
| Remove the menu entry | `python3 install.py --remove` |

**Missing PySide6?** If you have Python’s `venv` and `pip` modules, you can install PySide6 in the application folder.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install "PySide6>=6.6,<7"
python3 install.py
```
