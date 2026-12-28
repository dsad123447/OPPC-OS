"""Exercise GitHub download cleanup in memory, without network or user files."""
import hashlib
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source/desktop/usr/lib/lad"))
with patch.dict(sys.modules, lan=Mock(), oppc_i18n=Mock()):
    import github_updates as gh


class FullDisk(io.BytesIO):
    def write(self, data):
        raise OSError("disk full")


class Download(unittest.TestCase):
    def setUp(self):
        self.path = Mock()
        self.path.open.return_value = io.BytesIO()

    def download(self, body=b"deb"):
        manifest = dict(tag="v1.0.0", file="OPPC-test-armhf.deb", size=3,
                        sha256=hashlib.sha256(b"deb").hexdigest())
        url = f'https://github.com/{gh.REPO}/releases/download/{manifest["tag"]}/{manifest["file"]}'
        response = io.BytesIO(body)
        response.status, response.headers = 200, {}
        with patch.object(gh, "verify", return_value=manifest), \
                patch.object(gh.shutil, "disk_usage", return_value=Mock(free=2**21)), \
                patch.object(gh.urllib.request, "build_opener") as opener:
            opener.return_value.open.return_value = response
            gh.download(url, b"manifest", self.path)

    def test_final_flush_failure(self):
        self.path.open.return_value = io.BufferedWriter(FullDisk())
        with self.assertRaisesRegex(OSError, "disk full"):
            self.download()
        self.path.unlink.assert_called_once_with(missing_ok=True)

    def test_bad_digest(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.download(b"bad")
        self.path.unlink.assert_called_once_with(missing_ok=True)

    def test_existing_file(self):
        self.path.open.side_effect = FileExistsError
        with self.assertRaises(FileExistsError):
            self.download()
        self.path.open.assert_called_once_with("xb")
        self.path.unlink.assert_not_called()

    def test_success(self):
        self.download()
        self.assertTrue(self.path.open.return_value.closed)
        self.path.unlink.assert_not_called()


if __name__ == "__main__":
    unittest.main()
