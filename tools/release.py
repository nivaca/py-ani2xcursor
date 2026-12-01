#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Publica una versión de py-ani2xcursor, firmada, en GitHub y en Codeberg.

    python3 tools/release.py [--dry-run]

Pasos, en orden; se detiene en el primero que falle:

1. comprueba que el árbol está limpio y en main, que la versión del script
   y la del spec coinciden, que CHANGELOG.md tiene una entrada para ella y
   que la etiqueta vVERSIÓN no existe;
2. corre las pruebas (tools/test.py, en paralelo);
3. construye el RPM firmado (packaging/build-rpm.sh --sign), que se
   comprueba con solo la clave pública;
4. hace en build/release/ el código fuente (.tar.gz y .zip, con git
   archive), copia allí el RPM y la clave pública, firma cada archivo
   (ARCHIVO.asc) y SHA256SUMS, y comprueba las firmas en un GNUPGHOME
   temporal con solo la clave publicada (tools/sign_release.py);
5. etiqueta HEAD con vVERSIÓN, firmada (git tag --sign), y la comprueba;
6. sube main y la etiqueta a origin (GitHub) y a codeberg;
7. crea la versión en GitHub (gh) y en Codeberg (tools/codeberg.py, por la
   API), con los archivos, sus firmas y la clave;
8. deja en dist/ el .tar.gz, el .zip y el RPM (solo los más nuevos) y
   borra build/release/.

Las notas de la versión son su entrada de CHANGELOG.md.
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 14):
    sys.exit("tools/release.py needs Python 3.14 or later.")

ROOT = Path(__file__).resolve().parent.parent
NAME = "py-ani2xcursor"
# Same key as packaging/build-rpm.sh pins
KEY = "81870643CA221AF90C30554EBE6832CD35994948"
PUBLIC = ROOT / "packaging" / f"RPM-GPG-KEY-{NAME}"
OUT = ROOT / "build" / "release"
DIST = ROOT / "dist"
REMOTES = ("origin", "codeberg")


def read(*command: str) -> str:
    """Salida de una orden, sin el salto final."""
    return subprocess.run(command, cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout.strip()


def version() -> str:
    """La versión del script, que debe ser también la del spec."""
    script = re.search(r'^__version__ = "(.+)"', (ROOT / "ani2xcursor.py").read_text(), re.M)
    spec = re.search(r"^Version:\s*(\S+)", (ROOT / f"packaging/{NAME}.spec").read_text(), re.M)
    if not script or not spec or script[1] != spec[1]:
        sys.exit(f"release.py: the script says {script and script[1]}, the spec {spec and spec[1]}")
    return script[1]


def notes(ver: str) -> str:
    """La entrada de CHANGELOG.md para esta versión."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(ver)}\b.*?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m or not m[1].strip():
        sys.exit(f"release.py: CHANGELOG.md has no entry for {ver}")
    return m[1].strip() + "\n"


class Release:
    def __init__(self, dry_run: bool):
        self.dry_run = dry_run

    def run(self, description: str, *command, cwd=ROOT):
        """Run one step (with --dry-run, only show it)."""
        print(f"== {description}\n   {' '.join(map(str, command))}", flush=True)
        if not self.dry_run:
            subprocess.run([str(c) for c in command], cwd=cwd, check=True)

    def check(self, ver: str, tag: str):
        if read("git", "status", "--porcelain"):
            sys.exit("release.py: the tree has uncommitted changes")
        if read("git", "branch", "--show-current") != "main":
            sys.exit("release.py: not on main")
        if read("git", "tag", "--list", tag):
            sys.exit(f"release.py: the tag {tag} already exists")
        for tool in ("gpg", "gh", "rpmbuild", "rpmsign"):
            if not shutil.which(tool):
                sys.exit(f"release.py: {tool} not found")
        # El remoto de cada forja tiene que existir
        remotes = read("git", "remote").split()
        for remote in REMOTES:
            if remote not in remotes:
                sys.exit(f"release.py: no git remote {remote}")
        notes(ver)

    def __call__(self):
        ver = version()
        tag = f"v{ver}"
        title = f"{NAME} {ver}"
        self.check(ver, tag)
        print(f"Releasing {title}" + (" (dry run)" if self.dry_run else ""))

        self.run("Tests, in parallel", sys.executable, "tools/test.py")
        self.run("Signed RPM, checked with the public key", "packaging/build-rpm.sh", "--sign")

        # Código fuente de HEAD, con git archive
        files = [OUT / f"{NAME}-{ver}.tar.gz", OUT / f"{NAME}-{ver}.zip"]
        if not self.dry_run:
            shutil.rmtree(OUT, ignore_errors=True)
            OUT.mkdir(parents=True)
        for archive in files:
            self.run(f"Source: {archive.name}", "git", "archive", f"--prefix={NAME}-{ver}/",
                     "-o", archive, "HEAD")
        rpms = sorted((ROOT / "build/rpm/RPMS").glob("*/*.rpm")) if not self.dry_run else []
        for rpm in rpms:
            shutil.copy2(rpm, OUT / rpm.name)
            files.append(OUT / rpm.name)
        if not self.dry_run and not rpms:
            sys.exit("release.py: the RPM build left no RPM")
        self.run("Sign every file and SHA256SUMS, and check them with only the public key",
                 sys.executable, "tools/sign_release.py", "--key", KEY, "--public", PUBLIC,
                 "--sums", OUT / "SHA256SUMS", *files)
        key_copy = OUT / PUBLIC.name
        if not self.dry_run:
            shutil.copy2(PUBLIC, key_copy)
        assets = [*files, *(f.with_name(f.name + ".asc") for f in files),
                  OUT / "SHA256SUMS", OUT / "SHA256SUMS.asc", key_copy]

        self.run(f"Tag {tag}, signed", "git", "tag", "--sign", "--local-user", KEY,
                 "-m", title, tag)
        self.run(f"Check the signature of {tag}", "git", "tag", "--verify", tag)
        for remote in REMOTES:
            self.run(f"Push main and {tag} to {remote}", "git", "push", remote, "main",
                     f"refs/tags/{tag}")

        notes_file = OUT / "NOTES.md"
        if not self.dry_run:
            notes_file.write_text(notes(ver), encoding="utf-8")
        repo = "nivaca/" + NAME
        self.run("GitHub: make the release", "gh", "release", "create", tag, *assets,
                 "--repo", repo, "--title", title, "--notes-file", notes_file, "--verify-tag")
        self.run("Codeberg: make the release (API)", sys.executable, "tools/codeberg.py",
                 "--repo", repo, "create", tag, "--title", title, "--notes-file", notes_file,
                 *assets)

        # En dist/ solo los más nuevos: el .tar.gz y el .zip (el RPM ya lo dejó build-rpm.sh)
        if not self.dry_run:
            DIST.mkdir(exist_ok=True)
            for old in [*DIST.glob(f"{NAME}-*.tar.gz"), *DIST.glob(f"{NAME}-*.zip")]:
                old.unlink()
            for f in files[:2]:
                shutil.copy2(f, DIST / f.name)
            shutil.rmtree(OUT)
        print(f"Released {title}.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Publish a signed release of py-ani2xcursor.")
    parser.add_argument("--dry-run", action="store_true", help="only show the steps")
    args = parser.parse_args(argv)
    Release(args.dry_run)()


if __name__ == "__main__":
    main()
