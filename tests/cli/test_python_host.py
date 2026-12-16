"""Run with RMOJO_BIN pointing at a freshly built RMojo CLI."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(os.environ.get("RMOJO_BIN"), "set RMOJO_BIN to the CLI")
class PythonHost(unittest.TestCase):
    def invoke(self, source, suffix, enabled=True):
        with tempfile.TemporaryDirectory() as root:
            script = Path(root, "host sample" + suffix)
            script.write_text(source, encoding="utf-8")
            args = [os.environ["RMOJO_BIN"], "run"]
            if enabled:
                args += ["--python", sys.executable]
            return subprocess.run(
                [*args, str(script), "one argument; $HOME"],
                capture_output=True, text=True, timeout=20,
                env=dict(os.environ, RMOJO_NO_UPDATE="1"),
            )

    def test_hosts(self):
        cases = {
            ".py": "import sys\nprint(sys.argv[1])",
            ".mojo": (
                "from std.python import Python\n"
                "def main() raises:\n"
                "    var m = Python.import_module('sys')\n"
                "    print(m.argv[1])\n"
            ),
        }
        for suffix, source in cases.items():
            with self.subTest(suffix=suffix):
                result = self.invoke(source, suffix)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "one argument; $HOME")
                self.assertNotEqual(self.invoke(source, suffix, False).returncode, 0)

    def test_exit_status(self):
        self.assertEqual(self.invoke("raise SystemExit(23)", ".py").returncode, 23)

    def test_missing_module(self):
        result = self.invoke(
            "from std.python import Python\ndef main() raises:\n"
            "    var m = Python.import_module('absent_rmojo_module_001')", ".mojo"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ModuleNotFoundError", result.stderr)


if __name__ == "__main__":
    unittest.main()
