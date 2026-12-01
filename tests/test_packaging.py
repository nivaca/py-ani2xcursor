# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Pruebas del empaquetado: versiones iguales en todas partes, y la firma
de una versión con una clave desechable (nunca la del autor).
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT


def spec_version() -> str:
    spec = (ROOT / "packaging/py-ani2xcursor.spec").read_text()
    return re.search(r"^Version:\s*(\S+)", spec, re.M)[1]


class Versions(unittest.TestCase):
    def test_same_version_everywhere(self):
        script = re.search(r'^__version__ = "(.+)"', (ROOT / "ani2xcursor.py").read_text(), re.M)[1]
        self.assertEqual(script, spec_version())
        # Cada versión tiene su entrada en los dos registros de cambios
        for log in ("CHANGELOG.md", "CHANGELOG_es.md"):
            self.assertIn(f"## {script} ", (ROOT / log).read_text(encoding="utf-8"))
        title = (ROOT / "docs/DESCRIPCIÓN_es.md").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(title, f"# py-ani2xcursor {script}: descripción")

    def test_published_key_is_the_pinned_one(self):
        pinned = re.search(r'SIGNING_KEY:-([0-9A-F]{40})',
                           (ROOT / "packaging/build-rpm.sh").read_text())[1]
        self.assertIn(f'KEY = "{pinned}"', (ROOT / "tools/release.py").read_text())
        if shutil.which("gpg"):
            out = subprocess.run(["gpg", "--batch", "--with-colons", "--show-keys",
                                  ROOT / "packaging/RPM-GPG-KEY-py-ani2xcursor"],
                                 capture_output=True, text=True).stdout
            self.assertIn(f"fpr:::::::::{pinned}:", out)


@unittest.skipUnless(shutil.which("gpg") and shutil.which("gpgconf"), "gpg is not installed")
class Signing(unittest.TestCase):
    """tools/sign_release.py with a throwaway key in a temporary GNUPGHOME."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = self.tmp / "gnupg"
        self.home.mkdir(mode=0o700)
        self.env = dict(os.environ, GNUPGHOME=str(self.home))
        self.addCleanup(subprocess.run, ["gpgconf", "--kill", "all"], env=self.env,
                        capture_output=True)
        # Clave desechable, sin contraseña
        subprocess.run(["gpg", "--batch", "--pinentry-mode", "loopback", "--passphrase", "",
                        "--quick-gen-key", "Test Key <test@example.invalid>", "ed25519",
                        "sign", "1d"], env=self.env, check=True, capture_output=True)
        out = subprocess.run(["gpg", "--batch", "--with-colons", "--list-secret-keys"],
                             env=self.env, capture_output=True, text=True).stdout
        self.fpr = re.search(r"^fpr:+([0-9A-F]{40}):", out, re.M)[1]
        self.public = self.tmp / "KEY"
        self.public.write_bytes(subprocess.run(["gpg", "--batch", "--armor", "--export", self.fpr],
                                               env=self.env, capture_output=True).stdout)

    def sign(self, *files):
        return subprocess.run([sys.executable, ROOT / "tools/sign_release.py", "--key", self.fpr,
                               "--public", self.public, "--sums", self.tmp / "SHA256SUMS", *files],
                              env=self.env, capture_output=True, text=True)

    def test_sign_and_verify(self):
        a, b = self.tmp / "a.tar.gz", self.tmp / "b.zip"
        a.write_bytes(b"one")
        b.write_bytes(b"two")
        done = self.sign(a, b)
        self.assertEqual(done.returncode, 0, done.stderr)
        for f in ("a.tar.gz.asc", "b.zip.asc", "SHA256SUMS.asc"):
            self.assertTrue((self.tmp / f).is_file())
        sums = (self.tmp / "SHA256SUMS").read_text()
        self.assertIn("  a.tar.gz\n", sums)
        # sha256sum -c accepts the file
        check = subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=self.tmp,
                               capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout)

    def test_wrong_public_key_fails(self):
        a = self.tmp / "a.tar.gz"
        a.write_bytes(b"one")
        # Otra clave pública: las firmas no se comprueban
        self.public.write_text((ROOT / "packaging/RPM-GPG-KEY-py-ani2xcursor").read_text())
        done = self.sign(a)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("don't verify", done.stderr)


if __name__ == "__main__":
    unittest.main()
