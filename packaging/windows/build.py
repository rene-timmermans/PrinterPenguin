"""Bundle the executable and create the portable ZIP on Windows."""
from importlib.metadata import distribution
from pathlib import Path
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from printpenguin import __version__ as version

build = ROOT / "build"
build.mkdir(exist_ok=True)
dist = ROOT / "dist"
app = dist / "PrintPenguin"


def write_ico():
    # PNG-compressed ICO entries use the project's exact icons at each resolution.
    images = [(n, (ROOT / f"icons/{n}-apps-com.infodatek.printpenguin.png").read_bytes())
              for n in (16, 22, 24, 32, 48, 64, 128, 256)]
    offset = 6 + 16 * len(images)
    with (build / "printpenguin.ico").open("wb") as file:
        file.write(struct.pack("<HHH", 0, 1, len(images)))
        for n, data in images:
            file.write(struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset))
            offset += len(data)
        for _, data in images:
            file.write(data)


def bundle():
    write_ico()
    numbers = tuple(map(int, version.split("."))) + (0,)
    (build / "version.txt").write_text(f"""
VSVersionInfo(
    ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}),
    kids=[StringFileInfo([StringTable('040904B0', [
        StringStruct('FileDescription', 'PrintPenguin'),
        StringStruct('FileVersion', '{version}'),
        StringStruct('OriginalFilename', 'PrintPenguin.exe'),
        StringStruct('ProductName', 'PrintPenguin'),
        StringStruct('ProductVersion', '{version}')])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])])
""", encoding="utf-8")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir",
        "--windowed", "--name", "PrintPenguin", "--paths", ".", "--specpath", ".",
        "--icon", "build/printpenguin.ico", "--version-file", "build/version.txt",
        "--add-data", "icons/*-apps-com.infodatek.printpenguin.png:icons",
        "--add-data", "printpenguin/nl.json:printpenguin",
        "packaging/windows/launch.py",
    ], cwd=ROOT, check=True)
    shutil.copyfile(ROOT / "LICENSE", app / "LICENSE.txt")
    shutil.copyfile(ROOT / "docs/handleiding.md", app / "Handleiding.md")
    shutil.copyfile(ROOT / "docs/guide.md", app / "Guide.md")
    licenses = app / "licenses"
    licenses.mkdir(exist_ok=True)
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", licenses / "Python.txt")
    for package in ("PySide6-Essentials", "shiboken6"):
        metadata = distribution(package)
        for item in metadata.files or ():
            if item.name.lower().startswith(("license", "copying")):
                shutil.copyfile(metadata.locate_file(item), licenses / f"{package}-{item.name}")
    shutil.make_archive(str(dist / f"printpenguin-{version}-windows-x64"), "zip",
                        root_dir=dist, base_dir=app.name)


if __name__ == "__main__":
    bundle()
