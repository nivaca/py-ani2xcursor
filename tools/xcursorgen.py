#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Sustituto mínimo de xcursorgen: lee un archivo de configuración
(«tamaño xhot yhot archivo.png [retardo]» por línea) y escribe el cursor
Xcursor. Usa Pillow para leer los PNG.
"""

import struct
import sys
from pathlib import Path

from PIL import Image

if sys.version_info < (3, 14):
    sys.exit("xcursorgen.py needs Python 3.14 or later.")

USAGE = "usage: xcursorgen.py [-p PREFIX] [CONFIG [OUTPUT]]"


def premultiply(r: int, g: int, b: int, a: int) -> int:
    """ARGB con alfa premultiplicado, como lo pide Xcursor."""
    return (a << 24) | (r * a // 255 << 16) | (g * a // 255 << 8) | (b * a // 255)


def main() -> None:
    args = sys.argv[1:]
    prefix = Path(".")
    # Same options as the real xcursorgen (only -p matters here)
    if args[:1] == ["-p"]:
        prefix, args = Path(args[1]), args[2:]
    if len(args) > 2 or any(a.startswith("-") for a in args):
        sys.exit(USAGE)
    config = open(args[0], encoding="utf-8") if args else sys.stdin
    out = open(args[1], "wb") if len(args) > 1 else sys.stdout.buffer

    images = []
    for line in config:
        parts = line.split()
        # Líneas vacías o comentarios fuera
        if not parts or parts[0].startswith("#"):
            continue
        size, xhot, yhot = map(int, parts[:3])
        delay = int(parts[4]) if len(parts) > 4 else 0
        im = Image.open(prefix / parts[3]).convert("RGBA")
        w, h = im.size
        body = struct.pack("<9I", 36, 0xFFFD0002, size, 1, w, h, min(xhot, w - 1), min(yhot, h - 1), delay)
        # getdata() is deprecated in newer Pillow
        data = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
        pixels = [premultiply(*p) for p in data]
        body += struct.pack(f"<{len(pixels)}I", *pixels)
        images.append((size, body))

    # Cabecera, índice y luego las imágenes
    pos = 16 + 12 * len(images)
    toc = b""
    for size, body in images:
        toc += struct.pack("<3I", 0xFFFD0002, size, pos)
        pos += len(body)
    out.write(struct.pack("<4sIII", b"Xcur", 16, 0x10000, len(images)) + toc)
    out.write(b"".join(body for _, body in images))
    # Se cierran los archivos abiertos aquí (no stdin ni stdout)
    if args:
        config.close()
    if len(args) > 1:
        out.close()


if __name__ == "__main__":
    main()
