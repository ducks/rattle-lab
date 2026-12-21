"""Check the failure boundary independently of compiler availability."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from binaries import verify
from claims import binding


class Comparison(unittest.TestCase):
    def test_process_contract(self):
        cases = [([4], 7), ([9], 3)]
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "oracle"
            for body, failure in [
                ("printf '7\\n3\\n'", None),
                ("printf '7\\n2\\n'", ValueError),
                ("printf '7\\n3'", ValueError),
                ("printf '7\\n3\\n'; echo bad >&2", ValueError),
                ("printf '7\\n3\\n'; exit 1", subprocess.CalledProcessError),
            ]:
                with self.subTest(body=body):
                    exe.write_text("#!" + shutil.which("bash") + "\n" + body + "\n")
                    exe.chmod(0o700)
                    if failure:
                        with self.assertRaises(failure):
                            verify(exe, cases, tmp)
                    else:
                        verify(exe, cases, tmp)

    def test_reject_wrong_sign_convention(self):
        with self.assertRaises(ValueError):
            binding({"base": [-2, 2, -3, -3, 2], "target": [-2, 2, -1, 3, 2]})
