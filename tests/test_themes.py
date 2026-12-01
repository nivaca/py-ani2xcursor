# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Pruebas de las variantes: copia del juego, nombres, alias,
cursores SVG, instalación y desinstalación.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT, load, make_ani


def make_theme(root: Path, folder: str, name: str, scalable=False) -> Path:
    """Un juego de punteros mínimo, como los de verdad."""
    theme = root / folder
    cursors = theme / "cursors"
    cursors.mkdir(parents=True)
    (theme / "index.theme").write_text(
        f"[Icon Theme]\nName={name}\nName[es]={name} (es)\nComment=Test\n", encoding="utf-8")
    (theme / "cursor.theme").write_text(f"[Icon Theme]\nName={name}\n", encoding="utf-8")
    for f in ("default", "left_ptr_watch", "wait"):
        (cursors / f).write_bytes(b"old")
    # progress es un alias de un archivo propio, como en macOS-Monterey
    (cursors / "progress").symlink_to("left_ptr_watch")
    (cursors / "left_ptr").symlink_to("default")
    if scalable:
        (theme / "cursors_scalable/wait").mkdir(parents=True)
        (theme / "cursors_scalable/wait/metadata.json").write_text("[]")
        (theme / "cursors_scalable/progress").symlink_to("wait")
    return theme


class Variants(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = self.tmp / "home"
        (self.home / ".config").mkdir(parents=True)
        self.orig = self.tmp / "orig"
        self.dist = self.tmp / "dist"
        make_ani(self.tmp / "dino.ani")
        make_theme(self.orig / "one", "Plain", "Plain Set")
        make_theme(self.orig / "two/built", "Svg", "Svg-Set", scalable=True)
        # Sources only: must be skipped
        (self.orig / "src").mkdir(parents=True)
        (self.orig / "src/index.theme").write_text("[Icon Theme]\nName=Src\n")

    def run_script(self, *args):
        env = dict(os.environ, HOME=str(self.home))
        return subprocess.run(
            [sys.executable, ROOT / "ani2xcursor.py", self.tmp / "dino.ani",
             "--orig", self.orig, "--dist", self.dist, *args],
            env=env, capture_output=True, text=True, check=True).stdout

    def run_script_with(self, cursor, *args):
        env = dict(os.environ, HOME=str(self.home))
        return subprocess.run(
            [sys.executable, ROOT / "ani2xcursor.py", cursor,
             "--orig", self.orig, "--dist", self.dist, *args],
            env=env, capture_output=True, text=True, check=True).stdout

    def test_variants(self):
        out = self.run_script()
        self.assertIn("skipped src", out)
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()), ["Plain_Set-dino", "Svg-Set-dino"])
        plain = self.dist / "Plain_Set-dino"
        index = (plain / "index.theme").read_text()
        self.assertIn("Name=Plain Set-dino", index)
        self.assertIn("Name[es]=Plain Set (es)-dino", index)
        self.assertIn("Name=Plain Set-dino", (plain / "cursor.theme").read_text())

        cursors = plain / "cursors"
        # Roles are real files now, aliases point to them
        for role in ("wait", "progress"):
            self.assertFalse((cursors / role).is_symlink())
            self.assertEqual((cursors / role).read_bytes()[:4], b"Xcur")
        self.assertEqual(os.readlink(cursors / "left_ptr_watch"), "progress")
        self.assertEqual(os.readlink(cursors / "watch"), "wait")
        # Lo demás queda igual
        self.assertEqual((cursors / "default").read_bytes(), b"old")
        self.assertEqual(os.readlink(cursors / "left_ptr"), "default")
        self.assertFalse((plain / "cursors_scalable").exists())

        # El juego con SVG recibe también los cuadros SVG
        scalable = self.dist / "Svg-Set-dino/cursors_scalable"
        self.assertTrue((scalable / "progress/metadata.json").is_file())
        self.assertEqual(os.readlink(scalable / "half-busy"), "progress")
        # El original no se toca
        self.assertEqual((self.orig / "one/Plain/cursors/wait").read_bytes(), b"old")

    def test_same_name_stops_before_writing(self):
        # Otro juego con el mismo nombre que «Plain Set», en otra carpeta
        make_theme(self.orig / "three", "Other", "Plain Set")
        env = dict(os.environ, HOME=str(self.home))
        r = subprocess.run([sys.executable, ROOT / "ani2xcursor.py", self.tmp / "dino.ani",
                            "--orig", self.orig, "--dist", self.dist],
                           env=env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Plain_Set: one/Plain, three/Other", r.stderr)
        # Nothing was written
        self.assertFalse(self.dist.exists())

    def test_progress_companion(self):
        anis = self.tmp / "animated"
        anis.mkdir()
        make_ani(anis / "busy.ani", colors=(1,))
        make_ani(anis / "busy.progress.ani", colors=(9,), hot=(0, 0))
        make_ani(anis / "plain.ani", colors=(4,))
        env = dict(os.environ, HOME=str(self.home))
        run = lambda *a: subprocess.run([sys.executable, ROOT / "ani2xcursor.py", *a,
                                         "--animated", anis, "--orig", self.orig,
                                         "--dist", self.dist], env=env,
                                        capture_output=True, text=True)
        # La compañera no es un cursor aparte
        out = run("--list").stdout
        self.assertNotIn("busy.progress", out)
        self.assertIn("own progress cursor", out.splitlines()[0])
        r = run()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()),
                         ["Plain_Set-busy", "Plain_Set-plain", "Svg-Set-busy", "Svg-Set-plain"])
        busy = self.dist / "Plain_Set-busy/cursors"
        self.assertNotEqual((busy / "wait").read_bytes(), (busy / "progress").read_bytes())
        plain = self.dist / "Plain_Set-plain/cursors"
        self.assertEqual((plain / "wait").read_bytes(), (plain / "progress").read_bytes())
        # The SVG progress frames come from the companion (hotspot 0,0)
        meta = (self.dist / "Svg-Set-busy/cursors_scalable/progress/metadata.json").read_text()
        self.assertIn('"hotspot_x": 0', meta)

        # A damaged companion: the busy cursor serves for both, and it ends in error
        (anis / "busy.progress.ani").write_bytes(b"RIFF\0\0\0\0WAVE")
        r = run("busy")
        self.assertEqual(r.returncode, 1)
        self.assertIn("used for progress too", r.stderr)
        self.assertEqual((busy / "wait").read_bytes(), (busy / "progress").read_bytes())

    def test_rerun_and_foreign_folder(self):
        self.run_script()
        self.run_script()
        # Una carpeta ajena con el mismo nombre no se borra
        (self.dist / "Plain_Set-dino/.ani2xcursor").unlink()
        env = dict(os.environ, HOME=str(self.home))
        r = subprocess.run([sys.executable, ROOT / "ani2xcursor.py", self.tmp / "dino.ani",
                            "--orig", self.orig, "--dist", self.dist],
                           env=env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not made by this script", r.stderr)

    def test_folder_of_ani_files(self):
        anis = self.tmp / "animated"
        anis.mkdir()
        make_ani(anis / "dino.ani")
        make_ani(anis / "Busy Cat.ANI", colors=(2, 4))
        # Un archivo dañado se salta, pero el resultado es un error
        (anis / "broken.ani").write_bytes(b"RIFF\0\0\0\0WAVE")
        (anis / "notes.txt").write_text("not a cursor")
        env = dict(os.environ, HOME=str(self.home))
        r = subprocess.run([sys.executable, ROOT / "ani2xcursor.py", anis,
                            "--orig", self.orig, "--dist", self.dist],
                           env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("skipped broken.ani", r.stderr)
        self.assertEqual(sorted(p.name for p in self.dist.iterdir()),
                         ["Plain_Set-Busy_Cat", "Plain_Set-dino", "Svg-Set-Busy_Cat", "Svg-Set-dino"])
        self.assertIn("Name=Plain Set-Busy_Cat",
                      (self.dist / "Plain_Set-Busy_Cat/index.theme").read_text())

        # Dos archivos con el mismo sufijo: error, antes de hacer nada
        make_ani(anis / "Busy_Cat.ani")
        (anis / "broken.ani").unlink()
        r = subprocess.run([sys.executable, ROOT / "ani2xcursor.py", anis,
                            "--orig", self.orig, "--dist", self.tmp / "dist2"],
                           env=env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("give the suffix -Busy_Cat", r.stderr)
        self.assertFalse((self.tmp / "dist2").exists())

    def test_install_uninstall(self):
        icons = self.home / ".local/share/icons"
        legacy = self.home / ".icons"
        (legacy / "Other").mkdir(parents=True)
        self.run_script("--install")
        self.assertTrue((icons / "Plain_Set-dino/cursors/wait").is_file())
        self.assertEqual((legacy / "Plain_Set-dino").resolve(), (icons / "Plain_Set-dino").resolve())
        # Instalar de nuevo no falla
        self.run_script("--install")

        # Uninstalling by name leaves the other cursor's themes
        make_ani(self.tmp / "cat.ani")
        self.run_script_with(self.tmp / "cat.ani", "--install")
        # An older marker names no cursor: the folder name decides
        (icons / "Plain_Set-dino/.ani2xcursor").write_text("Made by ani2xcursor.py\n")
        self.run_script_with("dino", "--uninstall")
        self.assertEqual(sorted(p.name for p in icons.iterdir()), ["Plain_Set-cat", "Svg-Set-cat"])
        self.run_script_with(self.tmp / "dino.ani", "--install")

        (self.home / ".config/kcminputrc").write_text("[Mouse]\ncursorTheme=Svg-Set-dino\n")
        # Sin nombres, --uninstall quita todo lo instalado
        env = dict(os.environ, HOME=str(self.home))
        out = subprocess.run([sys.executable, ROOT / "ani2xcursor.py", "--uninstall"],
                             env=env, capture_output=True, text=True, check=True).stdout
        self.assertIn("was the active cursor theme", out)
        self.assertEqual(sorted(p.name for p in legacy.iterdir()), ["Other"])
        self.assertEqual(list(icons.iterdir()), [])


class Selection(unittest.TestCase):
    """Choosing which cursors of animated/ are converted."""

    @classmethod
    def setUpClass(cls):
        cls.a2x = load("ani2xcursor", ROOT / "ani2xcursor.py")

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.anim = self.tmp / "animated"
        self.anim.mkdir()
        for name in ("bibata", "Busy Cat", "dinosaur"):
            make_ani(self.anim / f"{name}.ani")

    def names(self, paths):
        return [p.stem for p in paths]

    def test_select(self):
        select = self.a2x.select
        # Sin nombres: todos, en orden alfabético
        self.assertEqual(self.names(select([], [], self.anim)), ["Busy Cat", "bibata", "dinosaur"])
        # Names in the order given, any case, with or without .ani, or as suffix
        self.assertEqual(self.names(select(["DINOSAUR", "bibata.ani", "Busy_Cat"], [], self.anim)),
                         ["dinosaur", "bibata", "Busy Cat"])
        self.assertEqual(self.names(select([], ["bibata", "Busy Cat"], self.anim)), ["dinosaur"])
        # Repeated names count once; a path outside animated/ also works
        other = self.tmp / "other.ani"
        make_ani(other)
        self.assertEqual(self.names(select(["dinosaur", "dinosaur", str(other)], [], self.anim)),
                         ["dinosaur", "other"])
        with self.assertRaises(SystemExit) as err:
            select(["hourglass"], [], self.anim)
        self.assertIn("Available: Busy Cat, bibata, dinosaur", str(err.exception))

    def test_menu_answers(self):
        available = self.a2x.select([], [], self.anim)
        parse = self.a2x.parse_choice
        self.assertEqual(self.names(parse("3 1", available)), ["dinosaur", "Busy Cat"])
        self.assertEqual(self.names(parse("1-2, dinosaur", available)), ["Busy Cat", "bibata", "dinosaur"])
        self.assertEqual(len(parse("all", available)), 3)
        self.assertEqual(parse("", available), [])
        with self.assertRaises(SystemExit):
            parse("4", available)

    def test_list_and_choose_without_terminal(self):
        run = lambda *a: subprocess.run([sys.executable, ROOT / "ani2xcursor.py",
                                         "--animated", self.anim, *a],
                                        capture_output=True, text=True, stdin=subprocess.DEVNULL)
        out = run("--list").stdout
        self.assertIn("Busy Cat", out)
        self.assertIn("themes named ...-Busy_Cat", out)
        r = run("--choose")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("needs a terminal", r.stderr)


if __name__ == "__main__":
    unittest.main()
