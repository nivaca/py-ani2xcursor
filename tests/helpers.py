# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Utilidades de las pruebas: cargar los módulos, hacer un .ani de prueba
y leer un archivo Xcursor.
"""

import importlib.util
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name: str, path: Path):
    """Carga un script como módulo (no hay paquete que importar)."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def chunk(cid: bytes, payload: bytes) -> bytes:
    """Un trozo RIFF, con el relleno a 2 bytes."""
    pad = b"\0" if len(payload) & 1 else b""
    return cid + struct.pack("<I", len(payload)) + payload + pad


def cur_4bpp(size: int, color: int, hot: tuple[int, int], invert: int = 0) -> bytes:
    """A .cur file of 4 bits: the right half in palette colour `color`, the
    left half masked out (transparent, or inverted if `invert` is not 0)."""
    header = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 4, 0, 0, 0, 0, 16, 0)
    # Paleta BGRA: el índice i es el color RGB (i, 2i, 3i)
    palette = b"".join(bytes([3 * i, 2 * i, i, 0]) for i in range(16))
    xor_stride = ((size * 4 + 31) // 32) * 4
    # Left half: index 0 (or `invert` there); right half: `color`
    left = (invert << 4) | invert
    half = size // 4
    xor = bytes([left] * half + [(color << 4) | color] * half
                + [0] * (xor_stride - 2 * half)) * size
    and_stride = ((size + 31) // 32) * 4
    # Mitad izquierda enmascarada (bits a 1)
    row = bytearray(and_stride)
    for x in range(size // 2):
        row[x // 8] |= 0x80 >> (x % 8)
    mask = bytes(row) * size
    dib = header + palette + xor + mask
    entry = struct.pack("<BBBBHHII", size, size, 16, 0, hot[0], hot[1], len(dib), 22)
    return struct.pack("<HHH", 0, 2, 1) + entry + dib


def make_ani(path: Path, colors=(1, 5, 9), size=32, hot=(3, 7), jiffies=6,
             seq=None, rates=None, invert=0) -> None:
    """Escribe un .ani de prueba, un cuadro por color."""
    frames = [cur_4bpp(size, c, hot, invert) for c in colors]
    nsteps = len(seq) if seq else len(frames)
    anih = struct.pack("<9I", 36, len(frames), nsteps, 0, 0, 0, 0, jiffies, 1 | (2 if seq else 0))
    body = b"ACON" + chunk(b"anih", anih)
    if rates:
        body += chunk(b"rate", struct.pack(f"<{len(rates)}I", *rates))
    if seq:
        body += chunk(b"seq ", struct.pack(f"<{len(seq)}I", *seq))
    fram = b"fram" + b"".join(chunk(b"icon", f) for f in frames)
    body += chunk(b"LIST", fram)
    path.write_bytes(b"RIFF" + struct.pack("<I", len(body)) + body)


def read_xcursor(path: Path) -> list[dict]:
    """Lee las imágenes de un archivo Xcursor."""
    data = path.read_bytes()
    magic, header, _version, ntoc = struct.unpack_from("<4sIII", data)
    assert magic == b"Xcur" and header == 16
    images = []
    for i in range(ntoc):
        kind, subtype, pos = struct.unpack_from("<3I", data, 16 + 12 * i)
        assert kind == 0xFFFD0002
        _h, _t, nominal, _v, w, h, xhot, yhot, delay = struct.unpack_from("<9I", data, pos)
        assert nominal == subtype
        pixels = struct.unpack_from(f"<{w * h}I", data, pos + 36)
        images.append(dict(nominal=nominal, width=w, height=h, xhot=xhot,
                           yhot=yhot, delay=delay, pixels=pixels))
    return images
