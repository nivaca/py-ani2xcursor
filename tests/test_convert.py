# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Pruebas de la conversión: lectura del .ani, escritura del Xcursor y de
los cuadros SVG, y el sustituto de xcursorgen.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT, load, make_ani, read_xcursor

a2x = load("ani2xcursor", ROOT / "ani2xcursor.py")


class ReadAni(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_frames_hotspot_and_delay(self):
        make_ani(self.tmp / "t.ani", colors=(1, 5, 9), hot=(3, 7), jiffies=6)
        anim = a2x.read_ani(self.tmp / "t.ani")
        self.assertEqual(len(anim), 3)
        frame, delay = anim[0]
        # 6 jiffies = 100 ms
        self.assertEqual(delay, 100)
        self.assertEqual((frame.width, frame.height, frame.xhot, frame.yhot), (32, 32, 3, 7))

    def test_mask_and_palette(self):
        make_ani(self.tmp / "t.ani", colors=(5,))
        frame, _ = a2x.read_ani(self.tmp / "t.ani")[0]
        # Left half is masked out, right half has colour 5 = RGB (5, 10, 15)
        self.assertEqual(frame.pixels[0], 0)
        self.assertEqual(frame.pixels[31], 0xFF000000 | (5 << 16) | (10 << 8) | 15)

    def test_inverted_pixels_are_black(self):
        # Máscara a 1 y color distinto de 0: en Windows invierte la pantalla
        make_ani(self.tmp / "t.ani", colors=(5,), invert=3)
        frame, _ = a2x.read_ani(self.tmp / "t.ani")[0]
        self.assertEqual(frame.pixels[0], 0xFF000000)

    def test_seq_and_rate(self):
        make_ani(self.tmp / "t.ani", colors=(1, 2), seq=[1, 0, 1], rates=[3, 6, 12])
        anim = a2x.read_ani(self.tmp / "t.ani")
        self.assertEqual([d for _, d in anim], [50, 100, 200])
        # El primer paso es el segundo cuadro
        self.assertEqual(anim[0][0].pixels[31] & 0xFF, 3 * 2)

    def test_not_an_ani(self):
        (self.tmp / "x.ani").write_bytes(b"RIFF\0\0\0\0WAVE")
        with self.assertRaises(SystemExit):
            a2x.read_ani(self.tmp / "x.ani")


class WriteCursor(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        make_ani(self.tmp / "t.ani", colors=(1, 5, 9), hot=(3, 7))
        self.anim = a2x.read_ani(self.tmp / "t.ani")

    def test_xcursor_sizes(self):
        a2x.write_xcursor(self.anim, self.tmp / "out")
        images = read_xcursor(self.tmp / "out")
        # Tres cuadros por cada tamaño nominal
        self.assertEqual(len(images), 3 * len(a2x.SIZES))
        for img in images:
            factor = a2x.SIZES[img["nominal"]]
            self.assertEqual(img["width"], round(32 * factor))
            self.assertEqual((img["xhot"], img["yhot"]), (int(3 * factor), int(7 * factor)))

    def test_premultiply(self):
        self.assertEqual(a2x.premultiply(0x80FF0000), 0x80800000)
        self.assertEqual(a2x.premultiply(0x00FFFFFF), 0)
        self.assertEqual(a2x.premultiply(0xFF123456), 0xFF123456)

    def test_svg_cursor(self):
        a2x.write_svg_cursor(self.anim, self.tmp / "wait", "wait")
        meta = json.loads((self.tmp / "wait/metadata.json").read_text())
        self.assertEqual(len(meta), 3)
        self.assertEqual(meta[0]["nominal_size"], a2x.SVG_NOMINAL)
        self.assertEqual((meta[0]["hotspot_x"], meta[0]["hotspot_y"]), (3, 7))
        svg = (self.tmp / "wait" / meta[0]["filename"]).read_text()
        # One rect per row: the right half only
        self.assertEqual(svg.count("<rect"), 32)
        self.assertIn('width="16"', svg)


class XcursorgenStandIn(unittest.TestCase):
    def test_same_format(self):
        from PIL import Image

        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        Image.new("RGBA", (24, 24), (255, 0, 0, 128)).save(tmp / "a.png")
        (tmp / "a.in").write_text("24 2 3 a.png 50\n# comment\n\n")
        subprocess.run([sys.executable, ROOT / "tools/xcursorgen.py", "-p", tmp,
                        tmp / "a.in", tmp / "a"], check=True)
        [img] = read_xcursor(tmp / "a")
        self.assertEqual((img["width"], img["xhot"], img["yhot"], img["delay"]), (24, 2, 3, 50))
        # Rojo al 50 % premultiplicado
        self.assertEqual(img["pixels"][0], 0x80800000)


if __name__ == "__main__":
    unittest.main()
