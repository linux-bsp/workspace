"""Exercise the public configuration targets in a disposable output parent."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class ConfigurationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)

    def make(self, *goals, error=None):
        result = subprocess.run(["make", f"OUT={self.out}", *goals],
                                env=dict(os.environ, MAKEFLAGS=""),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if error is None:
            self.assertEqual(result.returncode, 0, result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(error, result.stdout)

    def test_keep_configuration_and_reject_mixed_outputs(self):
        goals = ("config-am625", "config-pmc", "config-sdk")
        self.make(*goals)
        board = self.out / "am625/.config"
        pmc = self.out / "pmc-phytium-s5000c/.config"
        sdk = self.out / "am62x-sdk/.config"
        original = board.read_bytes() + b"# local changes\n"
        board.write_bytes(original)
        self.make(*goals)
        self.assertEqual(board.read_bytes(), original)
        for other in (pmc, sdk):
            board.write_bytes(other.read_bytes())
            self.make("config-am625", error="differs from")
            self.assertEqual(board.read_bytes(), other.read_bytes())

    def test_keep_unrecognized_files(self):
        marker = self.out / "am625/local"
        marker.parent.mkdir()
        marker.write_text("keep")
        self.make("config-am625", error="nonempty")
        self.assertEqual(marker.read_text(), "keep")
        self.assertFalse((marker.parent / ".config").exists())


if __name__ == "__main__":
    unittest.main()
