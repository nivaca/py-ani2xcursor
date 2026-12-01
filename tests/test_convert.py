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

from helpers import ROOT, cur_png, load, make_ani, make_ani_frames, png_bytes, read_xcursor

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
            factor = a2x.SIZES[img["nominal"]] / 32
            self.assertEqual(img["width"], a2x.SIZES[img["nominal"]])
            self.assertEqual((img["xhot"], img["yhot"]), (int(3 * factor), int(7 * factor)))

    def test_premultiply(self):
        self.assertEqual(a2x.premultiply(0x80FF0000), 0x80800000)
        self.assertEqual(a2x.premultiply(0x00FFFFFF), 0)
        self.assertEqual(a2x.premultiply(0xFF123456), 0xFF123456)

    def test_svg_cursor(self):
        a2x.write_svg_cursor(self.anim, self.tmp / "wait", "wait")
        meta = json.loads((self.tmp / "wait/metadata.json").read_text())
        self.assertEqual(len(meta), 3)
        self.assertEqual(meta[0]["nominal_size"], 24)
        self.assertEqual((meta[0]["hotspot_x"], meta[0]["hotspot_y"]), (3, 7))
        svg = (self.tmp / "wait" / meta[0]["filename"]).read_text()
        # One rect per row: the right half only
        self.assertEqual(svg.count("<rect"), 32)
        self.assertIn('width="16"', svg)


class PngFrames(unittest.TestCase):
    """Newer .ani files keep PNG images, often several sizes per frame."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def gradient(self, w):
        # Un degradado con alfa parcial, distinto en cada píxel
        return [(x * 7 % 256, y * 5 % 256, (x + y) % 256, (x * y) % 256) for y in range(w) for x in range(w)]

    def test_filters_and_palette(self):
        px = self.gradient(20)
        frame = a2x.decode_png(png_bytes(20, 20, px), 1, 2)
        self.assertEqual(frame.pixels, [(a << 24) | (r << 16) | (g << 8) | b for r, g, b, a in px])
        # Con paleta y transparencia en tRNS
        px = [(255, 0, 0, 255), (0, 0, 255, 128), (0, 0, 0, 0)] * 12
        frame = a2x.decode_png(png_bytes(6, 6, px, palette=True), 0, 0)
        self.assertEqual(frame.pixels[:3], [0xFFFF0000, 0x800000FF, 0])

    def test_sizes_and_hotspots(self):
        # Three sizes in each frame, each with its own hotspot
        sizes = [(16, (4, 4)), (32, (8, 8)), (64, (16, 16))]
        cur = cur_png([(png_bytes(w, w, [(9, 9, 9, 255)] * w * w), w, hot) for w, hot in sizes])
        make_ani_frames(self.tmp / "p.ani", [cur, cur])
        anim = a2x.read_ani(self.tmp / "p.ani")
        frame, delay = anim[0]
        self.assertEqual((len(anim), delay, frame.width), (2, 33, 64))
        self.assertEqual([f.width for f in frame.others], [16, 32])
        # Para 32 px se usa la imagen de 32, sin escalar
        self.assertIs(a2x.pick(frame, 32), frame.others[1])
        self.assertIs(a2x.pick(frame, 48), frame)
        self.assertIs(a2x.pick(frame, 128), frame)

        a2x.write_xcursor(anim, self.tmp / "out")
        hot = {img["nominal"]: (img["width"], img["xhot"]) for img in read_xcursor(self.tmp / "out")}
        self.assertEqual(hot, {24: (32, 8), 36: (48, 12), 48: (64, 16)})

    def test_shrink_averages(self):
        # Half opaque white, half transparent: shrinking gives white at half alpha
        px = [(255, 255, 255, 255) if x % 2 == 0 else (0, 0, 0, 0) for y in range(4) for x in range(4)]
        frame = a2x.decode_png(png_bytes(4, 4, px), 0, 0)
        small = a2x.scale(frame, 2)
        self.assertEqual(small.pixels, [0x7FFFFFFF] * 4)

    def test_smooth_frame_is_embedded_png(self):
        frame = a2x.decode_png(png_bytes(40, 40, self.gradient(40)), 20, 20)
        svg = a2x.frame_svg(frame)
        self.assertIn("data:image/png;base64,", svg)
        self.assertNotIn("<rect", svg)
        # El PNG incrustado se puede leer otra vez, igual
        import base64
        data = base64.b64decode(svg.split("base64,")[1].split('"')[0])
        self.assertEqual(a2x.decode_png(data, 0, 0).pixels, frame.pixels)
        a2x.write_svg_cursor([(frame, 50)], self.tmp / "wait", "wait")
        meta = json.loads((self.tmp / "wait/metadata.json").read_text())
        self.assertEqual(meta[0]["nominal_size"], 30)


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
