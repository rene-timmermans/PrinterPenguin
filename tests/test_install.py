import configparser
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux desktop entry")
class InstallTests(unittest.TestCase):
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / "user data"
        self.launcher = self.data / "applications/PrintPenguin.desktop"

    def run_installer(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "install.py"), *args],
            env={**os.environ, "XDG_DATA_HOME": str(self.data)},
            capture_output=True, text=True, timeout=10,
        )

    def test_application_menu(self):
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        if shutil.which("desktop-file-validate"):
            subprocess.run(["desktop-file-validate", str(self.launcher)], check=True)
        config = configparser.ConfigParser(interpolation=None)
        config.read(self.launcher, encoding="utf-8")
        entry = config["Desktop Entry"]
        self.assertEqual(entry["Categories"], "Qt;KDE;Office;")
        self.assertEqual(Path(entry["Path"]), ROOT)
        self.assertTrue(Path(entry["Icon"]).is_file())
        args = shlex.split(entry["Exec"].replace("%%", "%"))
        self.assertEqual(args[0], sys.executable)
        # Exercise the actual launcher without opening a window or scanning.
        help_text = subprocess.check_output(
            [*args, "--help"], cwd=entry["Path"], timeout=15, text=True)
        self.assertIn("--demo", help_text)
        old = self.launcher.with_name("PrinterPenguin.desktop")
        old.write_text("[Desktop Entry]\nX-PrinterPenguin-Launcher=true\n")
        self.assertEqual(self.run_installer().returncode, 0)
        self.assertFalse(old.exists())  # Replaced by the launcher with the new name.
        old.write_text("[Desktop Entry]\nName=Other\n")
        self.assertEqual(self.run_installer("--remove").returncode, 0)
        self.assertFalse(self.launcher.exists())
        self.assertTrue(old.exists())

    def test_does_not_replace_an_unrelated_launcher(self):
        self.launcher.parent.mkdir(parents=True)
        content = "[Desktop Entry]\nName=Other\n"
        self.launcher.write_text(content)
        for args in ([], ["--remove"]):
            self.assertNotEqual(self.run_installer(*args).returncode, 0)
            self.assertEqual(self.launcher.read_text(), content)
