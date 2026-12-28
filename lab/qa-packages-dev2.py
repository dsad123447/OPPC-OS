"""Local DEB dialogs with simulated package metadata, checks and subprocesses."""
import runpy
import stat
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

usr = Path(__file__).resolve().parents[1] / "source/desktop/usr"
sys.path.insert(0, str(usr / "lib/lad"))
with patch.dict(sys.modules, oppc_i18n=Mock(t=lambda ru, en, zh: en)):
    import package_check as checks
    install = runpy.run_path(str(usr / "bin/oppc-deb"))["main"]


class Progress(unittest.TestCase):
    def setUp(self):
        self.bar = self.enterContext(patch.object(checks.sp, "Popen")).return_value.__enter__.return_value
        self.bar.wait.return_value = 0
        self.check = self.enterContext(patch.object(checks, "check"))

    def test_cancel_during_hash(self):
        self.check.side_effect = lambda path, report: report(1, 2)
        self.bar.stdin.write.side_effect = BrokenPipeError()
        with self.assertRaises(SystemExit):
            checks.interactive(Path("demo.deb"))

    def test_progress_throttled(self):
        def verify(path, report):
            for n in range(1, 10001):
                report(n, 10000)
            return "digest", None
        self.check.side_effect = verify
        self.assertEqual(checks.interactive(Path("demo.deb")), ("digest", None))
        self.assertLessEqual(self.bar.stdin.flush.call_count, 101)


class FileValidation(unittest.TestCase):
    def test_incomplete_files(self):
        for name, size in (("demo.deb", 0), ("demo.deb.part", 512)):
            with self.subTest(name=name), patch.object(Path, "lstat", return_value=Mock(
                    st_mode=stat.S_IFREG, st_size=size)), patch.object(checks.os, "open") as opened:
                with self.assertRaises(ValueError):
                    checks.check(Path(name))
                opened.assert_not_called()


class Installer(unittest.TestCase):
    def setUp(self):
        self.file = Path("Тест 1.DEB").absolute()
        self.enterContext(patch.object(sys, "argv", ["oppc-deb", str(self.file)]))
        self.enterContext(patch.object(Path, "is_file", return_value=True))
        self.enterContext(patch.object(Path, "stat", return_value=Mock(st_size=50)))
        self.enterContext(patch.dict(install.__globals__, target=lambda path: "armhf"))
        self.enterContext(patch.object(checks, "interactive", return_value=("digest", None)))
        self.confirm = self.enterContext(patch.object(checks, "confirm", return_value=True))
        self.disk = self.enterContext(patch.object(install.__globals__["shutil"], "disk_usage", return_value=Mock(free=1074)))
        self.admin = self.enterContext(patch("os.execlp"))
        self.proc = self.enterContext(patch.object(checks.sp, "Popen")).return_value.__enter__.return_value
        self.sp = self.enterContext(patch.object(checks.sp, "call", return_value=0))
        self.enterContext(patch.object(checks.sp, "run", return_value=Mock(returncode=0, stdout="scan")))
        fields = {"--print-architecture": "armhf", "Package": "demo", "Architecture": "armhf",
                  "Installed-Size": "1", "Depends": "", "Version": "1", "Description": "demo"}
        self.enterContext(patch.object(checks.sp, "check_output", side_effect=lambda cmd, **kw: fields[cmd[-1]]))

    def test_cancel_scan(self):
        self.sp.side_effect = [0, 1, 0]
        install()
        self.proc.terminate.assert_called_once()
        self.assertEqual(self.sp.call_count, 2)
        self.admin.assert_not_called()

    def test_progress_error(self):
        self.sp.side_effect = [0, 255, 0]
        install()
        self.assertIn("--error", self.sp.call_args.args[0])
        self.admin.assert_not_called()

    def test_scan_failure(self):
        self.proc.wait.return_value = 1
        install()
        self.admin.assert_not_called()
        self.assertIn("--error", self.sp.call_args.args[0])

    def test_scan_success(self):
        self.proc.wait.return_value = 0
        install()
        self.admin.assert_called_once_with("oppc-admin", "oppc-admin", "install", str(self.file), "digest")

    def test_too_little_space(self):
        self.disk.return_value.free -= 1
        install()
        self.assertIn("--error", self.sp.call_args.args[0])
        self.confirm.assert_not_called()
        self.admin.assert_not_called()


if __name__ == "__main__":
    unittest.main()
