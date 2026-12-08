"""verify_release.py 的单元测试：不依赖真实 exe，用临时文件模拟发行包。"""
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("verify_release", REPO_ROOT / "tools" / "verify_release.py")
verify_release = importlib.util.module_from_spec(SPEC)
sys.modules["verify_release"] = verify_release
SPEC.loader.exec_module(verify_release)


class VerifyReleaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

        self.payload = b"fake-exe-bytes-for-testing\n" * 100
        self.exe = self.root / "Word\u6587\u4ef6\u67e5\u627e\u5668.exe"
        self.exe.write_bytes(self.payload)

        self.manifest = self.root / "manifest.json"
        self.manifest.write_text(
            json.dumps(
                {
                    "project": "word-file-finder",
                    "releases": [
                        {
                            "version": "1.1.0",
                            "file": self.exe.name,
                            "size": len(self.payload),
                            "sha256": hashlib.sha256(self.payload).hexdigest(),
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def run_main(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = verify_release.main(list(args))
        return code, buf.getvalue()

    def test_sha256_of_matches_hashlib(self):
        self.assertEqual(verify_release.sha256_of(self.exe), hashlib.sha256(self.payload).hexdigest())

    def test_passing_file_returns_zero(self):
        code, out = self.run_main(str(self.exe), "--manifest", str(self.manifest))
        self.assertEqual(code, 0)
        self.assertIn("全部通过", out)

    def test_tampered_file_returns_one(self):
        self.exe.write_bytes(self.payload + b"tampered")
        code, out = self.run_main(str(self.exe), "--manifest", str(self.manifest))
        self.assertEqual(code, 1)
        self.assertIn("SHA256", out)

    def test_unknown_file_returns_one(self):
        other = self.root / "unknown.exe"
        other.write_bytes(b"x")
        code, out = self.run_main(str(other), "--manifest", str(self.manifest))
        self.assertEqual(code, 1)
        self.assertIn("清单里没有", out)

    def test_source_name_alias_is_accepted(self):
        """发行包改成 ASCII 名后，用构建时的原始文件名也要能校验通过。"""
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["releases"][0]["source_name"] = data["releases"][0]["file"]
        data["releases"][0]["file"] = "word-file-finder-v1.1.0.exe"
        self.manifest.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        code, out = self.run_main(str(self.exe), "--manifest", str(self.manifest))
        self.assertEqual(code, 0, out)
        self.assertIn("全部通过", out)

    def test_missing_file_returns_one(self):
        code, out = self.run_main(str(self.root / "nope.exe"), "--manifest", str(self.manifest))
        self.assertEqual(code, 1)
        self.assertIn("不存在", out)

    def test_list_mode_returns_zero(self):
        code, out = self.run_main("--list", "--manifest", str(self.manifest))
        self.assertEqual(code, 0)
        self.assertIn("1.1.0", out)

    def test_no_args_prints_help(self):
        code, _ = self.run_main("--manifest", str(self.manifest))
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
