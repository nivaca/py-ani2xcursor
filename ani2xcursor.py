#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Convierte cursores animados de Windows (.ani) en cursores Xcursor
animados, el formato que usan KDE Plasma y X11/Wayland en Linux, y crea con
cada uno una variante de cada juego de punteros de pointers/orig/, que deja
en pointers/dist/. La variante lleva como sufijo el nombre del .ani
(dinosaur.ani da «Breeze Dark-dinosaur»).

En cada variante, el cursor de espera (wait) y el de trabajo en segundo
plano (progress) pasan a ser el del .ani; el resto queda como estaba.
Solo usa la biblioteca estándar.
"""

import argparse
import base64
import configparser
import json
import re
import shutil
import struct
import sys
import tempfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path

if sys.version_info < (3, 14):
    sys.exit("ani2xcursor needs Python 3.14 or later.")

# Texto de --help (en inglés, para la interfaz)
HELP = """\
Convert Windows animated cursors (.ani) into animated Xcursors (the format
KDE Plasma uses). For each .ani, every pointer set found in pointers/orig
gets a copy in pointers/dist, named after the .ani ("Breeze Dark-dinosaur"
for dinosaur.ani), with that cursor as the busy and progress cursors."""

__version__ = "1.3.0"

HERE = Path(__file__).resolve().parent

# En una copia del código, animated/ y pointers/ están junto al script;
# instalado (/usr/bin/ani2xcursor), se usan los de la carpeta actual
BASE = HERE if (HERE / "animated").is_dir() else Path.cwd()

# Por omisión se leen todos los .ani de esta carpeta
ANIMATED = BASE / "animated"

# NAME.progress.ani, beside NAME.ani, is the progress cursor of NAME's themes
PROGRESS_TAG = ".progress"

# Archivo que marca una carpeta como hecha por este script
MARKER = ".ani2xcursor"

# Where KDE looks for the user's own cursor themes
ICONS = Path.home() / ".local/share/icons"

# Plasma's cursor settings only list themes in ~/.icons and /usr/share/icons,
# so each installed set also gets a link there
LEGACY = Path.home() / ".icons"

# Tamaño nominal -> ancho de la imagen, como en Breeze (24 = imagen de 32 px)
SIZES = {24: 32, 36: 48, 48: 64}

# SVG frames get nominal size 3/4 of their width (32 px -> 24, as in Breeze)
SVG_NOMINAL_RATIO = 3 / 4

# Más tramos que esto: el cuadro no es dibujo de píxeles y va como PNG
SVG_MAX_RECTS = 1500

# Cursor roles and the aliases that must point to them
ROLES = {
    "wait": ["watch", "0426c94ea35c87780ff01dc239897213"],
    "progress": [
        "half-busy",
        "00000000000000020006000e7e9ffc3f",
        "08e8e1c95fe2fc01f976f1e063a24ccd",
        "3ecb610c1bf2410f44200f48c40d3599",
        "half_busy",
        "left_ptr_watch",
    ],
}


@dataclass
class Frame:
    """Un cuadro: píxeles ARGB (no premultiplicados), fila por fila."""

    width: int
    height: int
    xhot: int
    yhot: int
    pixels: list[int]
    # Other sizes of the same frame, if the .cur has several
    others: list["Frame"] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Lectura del .ani
# ---------------------------------------------------------------------------


def riff_chunks(data: bytes, start: int, end: int):
    """Yield (id, payload) for each RIFF chunk between start and end."""
    pos = start
    while pos + 8 <= end:
        cid = data[pos : pos + 4]
        (size,) = struct.unpack_from("<I", data, pos + 4)
        yield cid, data[pos + 8 : pos + 8 + size]
        # Los trozos van alineados a 2 bytes
        pos += 8 + size + (size & 1)


def decode_dib(dib: bytes, xhot: int, yhot: int) -> Frame:
    """Decodifica un mapa de bits DIB de icono (XOR + máscara AND)."""
    hsize, width, height2, _planes, bpp = struct.unpack_from("<IiiHH", dib)
    (ncolors,) = struct.unpack_from("<I", dib, 32)
    # La altura cuenta dos veces: imagen y máscara
    height = abs(height2) // 2
    pos = hsize

    # Paleta (BGRA) para 1, 4 y 8 bits
    palette = []
    if bpp <= 8:
        ncolors = ncolors or (1 << bpp)
        for i in range(ncolors):
            b, g, r, _ = dib[pos + 4 * i : pos + 4 * i + 4]
            palette.append((r << 16) | (g << 8) | b)
        pos += 4 * ncolors

    # Cada fila ocupa un múltiplo de 4 bytes
    xor_stride = ((width * bpp + 31) // 32) * 4
    and_stride = ((width + 31) // 32) * 4
    xor_off = pos
    and_off = xor_off + xor_stride * height

    # Primero se leen color, alfa y bit de máscara de cada píxel
    raw = []
    has_alpha = False
    for y in range(height):
        # Las filas van de abajo hacia arriba
        row = height - 1 - y
        xrow = xor_off + row * xor_stride
        arow = and_off + row * and_stride
        for x in range(width):
            a = 0
            if bpp == 32:
                b, g, r, a = dib[xrow + 4 * x : xrow + 4 * x + 4]
                rgb = (r << 16) | (g << 8) | b
                has_alpha |= a != 0
            elif bpp == 24:
                b, g, r = dib[xrow + 3 * x : xrow + 3 * x + 3]
                rgb = (r << 16) | (g << 8) | b
            else:
                # Palette index packed inside the byte
                bit = x * bpp
                byte = dib[xrow + bit // 8]
                shift = 8 - bpp - (bit % 8)
                rgb = palette[(byte >> shift) & ((1 << bpp) - 1)]
            # Some 32-bit frames come without an AND mask
            if arow + x // 8 < len(dib):
                masked = (dib[arow + x // 8] >> (7 - x % 8)) & 1
            else:
                masked = 0
            raw.append((rgb, a, masked))

    pixels = []
    for rgb, a, masked in raw:
        if has_alpha:
            # Con canal alfa, la máscara no cuenta
            pixels.append((a << 24) | rgb)
        elif not masked:
            pixels.append(0xFF000000 | rgb)
        elif rgb:
            # Inverted pixel in Windows; ARGB can't do that, so draw it black
            pixels.append(0xFF000000)
        else:
            pixels.append(0)

    return Frame(width, height, xhot, yhot, pixels)


def paeth(a: int, b: int, c: int) -> int:
    """Predictor Paeth del filtro 4 de PNG."""
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def decode_png(png: bytes, xhot: int, yhot: int) -> Frame:
    """Decode a PNG frame (8 bits, not interlaced), as newer .ani files have."""
    pos = 8
    idat = b""
    palette: list[int] = []
    trns = b""
    while pos < len(png):
        (size,) = struct.unpack_from(">I", png, pos)
        cid = png[pos + 4 : pos + 8]
        body = png[pos + 8 : pos + 8 + size]
        if cid == b"IHDR":
            width, height, depth, ctype, _c, _f, interlace = struct.unpack(">IIBBBBB", body)
        elif cid == b"PLTE":
            palette = [(body[i] << 16) | (body[i + 1] << 8) | body[i + 2]
                       for i in range(0, len(body), 3)]
        elif cid == b"tRNS":
            trns = body
        elif cid == b"IDAT":
            idat += body
        pos += 12 + size
    if depth != 8 or interlace:
        sys.exit(f"PNG frame with {depth}-bit depth or interlace is not supported.")

    # Bytes por píxel según el tipo de color
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = width * bpp
    raw = zlib.decompress(idat)
    prev = bytearray(stride)
    pixels = []
    for y in range(height):
        start = y * (stride + 1)
        kind = raw[start]
        line = bytearray(raw[start + 1 : start + 1 + stride])
        # Se deshace el filtro de la fila
        for i in range(stride):
            left = line[i - bpp] if i >= bpp else 0
            if kind == 1:
                line[i] = (line[i] + left) & 255
            elif kind == 2:
                line[i] = (line[i] + prev[i]) & 255
            elif kind == 3:
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
            elif kind == 4:
                up_left = prev[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + paeth(left, prev[i], up_left)) & 255
        for x in range(width):
            px = line[x * bpp : x * bpp + bpp]
            if ctype == 6:
                r, g, b, a = px
            elif ctype == 2:
                (r, g, b), a = px, 255
            elif ctype == 4:
                r = g = b = px[0]
                a = px[1]
            elif ctype == 0:
                r = g = b = px[0]
                a = 255
            else:
                # Palette, with alpha from tRNS when present
                c = palette[px[0]]
                r, g, b = c >> 16, (c >> 8) & 255, c & 255
                a = trns[px[0]] if px[0] < len(trns) else 255
            pixels.append((a << 24) | (r << 16) | (g << 8) | b)
        prev = line
    return Frame(width, height, xhot, yhot, pixels)


def decode_icon(data: bytes) -> Frame:
    """Lee un archivo ICO/CUR: la imagen más grande, con las demás en others."""
    _reserved, kind, count = struct.unpack_from("<HHH", data)
    frames = []
    for i in range(count):
        _w, _h, _c, _r, hx, hy, size, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
        # En un .ico (tipo 1) esos campos no son el punto activo
        if kind != 2:
            hx = hy = 0
        payload = data[offset : offset + size]
        if payload.startswith(b"\x89PNG"):
            frame = decode_png(payload, hx, hy)
        else:
            frame = decode_dib(payload, hx, hy)
        # The declared width may differ from the image's (apple_cursor says 65
        # for 96 px); the hotspot is in pixels of the image all the same
        frames.append(frame)
    frames.sort(key=lambda f: f.width)
    largest = frames[-1]
    largest.others = frames[:-1]
    return largest


def read_ani(path: Path) -> list[tuple[Frame, int]]:
    """Devuelve la animación como lista de (cuadro, retardo en ms)."""
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"ACON":
        sys.exit(f"{path}: not an animated cursor (RIFF ACON).")

    header = None
    icons: list[bytes] = []
    rates: list[int] | None = None
    seq: list[int] | None = None
    for cid, payload in riff_chunks(data, 12, len(data)):
        if cid == b"anih":
            header = struct.unpack_from("<9I", payload)
        elif cid == b"rate":
            rates = list(struct.unpack(f"<{len(payload) // 4}I", payload))
        elif cid == b"seq ":
            seq = list(struct.unpack(f"<{len(payload) // 4}I", payload))
        elif cid == b"LIST" and payload[:4] == b"fram":
            # Los cuadros: un trozo "icon" por cada uno
            icons = [p for c, p in riff_chunks(payload, 4, len(payload)) if c == b"icon"]
    if header is None or not icons:
        sys.exit(f"{path}: missing anih header or frames.")

    _cb, nframes, nsteps, *_rest, jiffies, _flags = header
    frames = [decode_icon(icon) for icon in icons[:nframes]]
    # Without "seq " the steps are the frames in order
    seq = seq or list(range(len(frames)))
    nsteps = nsteps or len(seq)
    rates = rates or [jiffies] * nsteps
    # Un jiffy es 1/60 s
    return [(frames[seq[i]], max(1, round(rates[i] * 1000 / 60))) for i in range(nsteps)]


# ---------------------------------------------------------------------------
# Escritura del Xcursor
# ---------------------------------------------------------------------------


def pick(frame: Frame, target: int) -> Frame:
    """La imagen del cuadro más adecuada para target píxeles: la menor que
    no sea más chica, o la mayor de todas."""
    sizes = sorted([frame, *frame.others], key=lambda f: f.width)
    for f in sizes:
        if f.width >= target:
            return f
    return sizes[-1]


def shrink(frame: Frame, w: int, h: int) -> list[int]:
    """Reduce by averaging the source pixels under each target pixel (with
    premultiplied colour, so transparent pixels leave no dark fringe)."""
    fx, fy = frame.width / w, frame.height / h
    out = []
    for y in range(h):
        y0, y1 = int(y * fy), max(int(y * fy) + 1, int((y + 1) * fy))
        for x in range(w):
            x0, x1 = int(x * fx), max(int(x * fx) + 1, int((x + 1) * fx))
            ta = tr = tg = tb = n = 0
            for sy in range(y0, y1):
                row = sy * frame.width
                for sx in range(x0, x1):
                    p = frame.pixels[row + sx]
                    a = p >> 24
                    ta += a
                    tr += ((p >> 16) & 255) * a
                    tg += ((p >> 8) & 255) * a
                    tb += (p & 255) * a
                    n += 1
            if ta == 0:
                out.append(0)
                continue
            out.append(((ta // n) << 24) | ((tr // ta) << 16) | ((tg // ta) << 8) | (tb // ta))
    return out


def scale(frame: Frame, target: int) -> Frame:
    """Lleva el cuadro a target píxeles de ancho. Para agrandar, vecino más
    cercano (el dibujo de píxeles sigue nítido); para achicar, promedio."""
    factor = target / frame.width
    if factor == 1:
        return frame
    w, h = target, round(frame.height * factor)
    if factor > 1:
        pixels = [
            frame.pixels[int(y / factor) * frame.width + int(x / factor)]
            for y in range(h)
            for x in range(w)
        ]
    else:
        pixels = shrink(frame, w, h)
    hx = min(w - 1, int(frame.xhot * factor))
    hy = min(h - 1, int(frame.yhot * factor))
    return Frame(w, h, hx, hy, pixels)


def premultiply(argb: int) -> int:
    """Xcursor guarda el ARGB con alfa premultiplicado."""
    a = argb >> 24
    if a == 255 or a == 0:
        return argb if a else 0
    r = ((argb >> 16) & 255) * a // 255
    g = ((argb >> 8) & 255) * a // 255
    b = (argb & 255) * a // 255
    return (a << 24) | (r << 16) | (g << 8) | b


def write_xcursor(anim: list[tuple[Frame, int]], out: Path) -> None:
    """Write every step at every nominal size into one Xcursor file."""
    images = []
    for nominal, target in SIZES.items():
        for frame, delay in anim:
            f = scale(pick(frame, target), target)
            body = struct.pack(
                "<9I", 36, 0xFFFD0002, nominal, 1, f.width, f.height, f.xhot, f.yhot, delay
            )
            body += struct.pack(f"<{len(f.pixels)}I", *map(premultiply, f.pixels))
            images.append((nominal, body))

    # Cabecera de 16 bytes y una entrada de 12 por imagen en el índice
    ntoc = len(images)
    pos = 16 + 12 * ntoc
    toc = b""
    for nominal, body in images:
        toc += struct.pack("<3I", 0xFFFD0002, nominal, pos)
        pos += len(body)
    blob = struct.pack("<4sIII", b"Xcur", 16, 0x10000, ntoc) + toc
    blob += b"".join(body for _, body in images)
    out.write_bytes(blob)


def encode_png(frame: Frame) -> bytes:
    """Un PNG RGBA mínimo del cuadro (sin filtros), para incrustarlo."""
    def chunk(cid: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + cid + body
                + struct.pack(">I", zlib.crc32(cid + body)))

    rows = b""
    for y in range(frame.height):
        rows += b"\0" + b"".join(
            struct.pack(">I", ((p & 0xFFFFFF) << 8) | (p >> 24))
            for p in frame.pixels[y * frame.width : (y + 1) * frame.width])
    ihdr = struct.pack(">IIBBBBB", frame.width, frame.height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def frame_svg(frame: Frame) -> str:
    """Un cuadro como SVG: un rectángulo por cada tramo de píxeles iguales,
    o, si el dibujo es suave (alfa parcial, muchos tramos), el PNG dentro."""
    w, h = frame.width, frame.height
    rects = []
    for y in range(h):
        x = 0
        while x < w:
            p = frame.pixels[y * w + x]
            # Run of equal pixels on this row
            run = 1
            while x + run < w and frame.pixels[y * w + x + run] == p:
                run += 1
            a = p >> 24
            if a:
                opacity = "" if a == 255 else f' fill-opacity="{a / 255:.3f}"'
                rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" '
                             f'fill="#{p & 0xFFFFFF:06x}"{opacity}/>')
            x += run
    smooth = any(0 < (p >> 24) < 255 for p in frame.pixels)
    if smooth or len(rects) > SVG_MAX_RECTS:
        # Embedded image: Plasma scales it smoothly, which suits these frames
        data = base64.b64encode(encode_png(frame)).decode("ascii")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
                f'viewBox="0 0 {w} {h}">\n'
                f'<image width="{w}" height="{h}" '
                f'xlink:href="data:image/png;base64,{data}"/>\n</svg>\n')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" shape-rendering="crispEdges">\n'
            + "\n".join(rects) + "\n</svg>\n")


def write_svg_cursor(anim: list[tuple[Frame, int]], out: Path, name: str) -> None:
    """Escribe el cursor SVG de Plasma 6: los cuadros y su metadata.json."""
    out.mkdir(parents=True)
    meta = []
    for i, (frame, delay) in enumerate(anim, 1):
        filename = f"{name}-{i:02d}.svg"
        (out / filename).write_text(frame_svg(frame), encoding="utf-8")
        meta.append({
            "filename": filename,
            "delay": delay,
            "hotspot_x": frame.xhot,
            "hotspot_y": frame.yhot,
            "nominal_size": round(frame.width * SVG_NOMINAL_RATIO),
        })
    (out / "metadata.json").write_text(json.dumps(meta, indent=4) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Juegos de punteros
# ---------------------------------------------------------------------------


def find_themes(root: Path) -> list[Path]:
    """Carpetas con index.theme y cursors/, menos nuestras variantes."""
    found = []
    for index in sorted(root.rglob("index.theme")):
        theme = index.parent
        if (theme / MARKER).exists():
            continue
        if (theme / "cursors").is_dir():
            found.append(theme)
        else:
            # Sources only: the set has to be built first
            print(f"skipped {theme.relative_to(root)}: no cursors/ folder (not built)")
    return found


def theme_name(index: Path) -> str:
    """Nombre del juego según su index.theme (o el de la carpeta)."""
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    cfg.read(index, encoding="utf-8")
    return cfg.get("Icon Theme", "Name", fallback=index.parent.name)


def folder_name(name: str) -> str:
    """Nombre de carpeta: las palabras del nombre, unidas con «_»."""
    return "_".join(re.findall(r"[\w.]+(?:-[\w.]+)*", name)) or "theme"


def remove(path: Path) -> None:
    """Borra un archivo, un enlace o una carpeta, si existe."""
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def suffix_for(ani: Path) -> str:
    """Sufijo de las variantes de un .ani: «-» y el nombre del archivo."""
    return "-" + folder_name(ani.stem)


def rename_index(src: Path, dst: Path, suffix: str) -> str:
    """Copy a .theme file, adding the suffix to Name and its translations."""
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    cfg.optionxform = str  # keep the case of the keys
    cfg.read(src, encoding="utf-8")
    section = cfg["Icon Theme"]
    for key in list(section):
        if key == "Name" or key.startswith("Name["):
            section[key] = section[key] + suffix
    with dst.open("w", encoding="utf-8") as fh:
        cfg.write(fh, space_around_delimiters=False)
    return section["Name"]


def make_variant(theme: Path, roles: dict, root: Path, suffix: str) -> Path:
    """Crea la variante de un juego con un cursor, junto a las demás en root.
    roles da, por rol (wait, progress), el Xcursor escrito y su animación."""
    # La carpeta sale del nombre del juego (en capitaine es solo «dark»)
    out = root / (folder_name(theme_name(theme / "index.theme")) + suffix)
    if out.exists():
        # Solo se borra si la hizo este script
        if not (out / MARKER).exists():
            sys.exit(f"{out} exists and was not made by this script; not touching it.")
        shutil.rmtree(out)
    # symlinks=True conserva los alias como enlaces
    shutil.copytree(theme, out, symlinks=True)
    name = rename_index(theme / "index.theme", out / "index.theme", suffix)
    # Some sets also carry a cursor.theme with the same name
    if (theme / "cursor.theme").is_file():
        rename_index(theme / "cursor.theme", out / "cursor.theme", suffix)

    cursors = out / "cursors"
    scalable = out / "cursors_scalable"
    for role, aliases in ROLES.items():
        cursor_file, anim = roles[role]
        # Rol y alias se rehacen: un alias puede ser un archivo propio
        # (en macOS-Monterey, progress apunta a left_ptr_watch)
        remove(cursors / role)
        shutil.copyfile(cursor_file, cursors / role)
        for alias in aliases:
            remove(cursors / alias)
            (cursors / alias).symlink_to(role)

        # Plasma 6 prefers the SVG cursors when the set has them
        if scalable.is_dir():
            remove(scalable / role)
            write_svg_cursor(anim, scalable / role, role)
            for alias in aliases:
                remove(scalable / alias)
                (scalable / alias).symlink_to(role)

    # La marca guarda también el cursor, para --uninstall NOMBRE
    (out / MARKER).write_text(f"Made by ani2xcursor.py from {theme}\ncursor: {suffix}\n",
                              encoding="utf-8")
    print(f"{out.relative_to(root.parent)}  ({name})")
    return out


def install(out: Path) -> None:
    """Copia una variante a ~/.local/share/icons y la enlaza desde ~/.icons."""
    dest = ICONS / out.name
    if dest.exists():
        # Igual que en dist/: solo se reemplaza lo hecho aquí
        if not (dest / MARKER).exists():
            sys.exit(f"{dest} exists and was not made by this script.")
        shutil.rmtree(dest)
    shutil.copytree(out, dest, symlinks=True)
    print(f"  installed in {dest}")

    # Enlace en ~/.icons, como los demás temas de esa carpeta
    link = LEGACY / out.name
    if link.is_symlink() and link.resolve() == dest.resolve():
        return
    if link.exists() or link.is_symlink():
        sys.exit(f"{link} exists and is not a link to {dest}; not touching it.")
    LEGACY.mkdir(exist_ok=True)
    link.symlink_to(dest)
    print(f"  linked from {link}")


def current_cursor_theme() -> str:
    """Tema de cursor activo en Plasma (cursorTheme en kcminputrc)."""
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    cfg.optionxform = str
    try:
        cfg.read(Path.home() / ".config/kcminputrc", encoding="utf-8")
    except configparser.Error:
        return ""
    return cfg.get("Mouse", "cursorTheme", fallback="")


def made_with(theme: Path, suffix: str) -> bool:
    """¿Se hizo este tema con el cursor de ese sufijo?"""
    marker = (theme / MARKER).read_text(encoding="utf-8", errors="replace")
    if "\ncursor: " in marker:
        return f"\ncursor: {suffix}\n" in marker
    # Older markers name no cursor: go by the folder name
    return theme.name.endswith(suffix)


def uninstall(names: list[str]) -> None:
    """Remove the sets this script installed (only those of the cursors
    named, if any), and their links in ~/.icons."""
    # Solo las carpetas con la marca; nada más se toca
    ours = sorted(p.parent for p in ICONS.glob(f"*/{MARKER}")) if ICONS.is_dir() else []
    if names:
        suffixes = [suffix_for(Path(n)) for n in names]
        ours = [t for t in ours if any(made_with(t, s) for s in suffixes)]
    if not ours:
        print(f"Nothing to uninstall in {ICONS}.")
        return
    active = current_cursor_theme()
    for theme in ours:
        # First the link in ~/.icons, only if it points to our folder
        link = LEGACY / theme.name
        if link.is_symlink() and link.resolve() == theme.resolve():
            link.unlink()
            print(f"removed {link}")
        shutil.rmtree(theme)
        print(f"removed {theme}")
        if theme.name == active:
            # Plasma volverá al tema por defecto
            print(f"  note: {active} was the active cursor theme; choose another "
                  "one in System Settings > Appearance > Cursors.")


def ani_files(paths: list[Path]) -> list[Path]:
    """Los .ani pedidos: archivos tal cual, carpetas por su contenido."""
    found = []
    for path in paths:
        if path.is_dir():
            # .ani o .ANI, en orden alfabético; los NAME.progress.ani van
            # con su NAME.ani, no solos
            found += sorted(p for p in path.iterdir() if p.suffix.lower() == ".ani"
                            and not p.stem.lower().endswith(PROGRESS_TAG))
        elif path.is_file():
            found.append(path)
        else:
            sys.exit(f"{path}: no such file or folder.")
    return found


def find_name(name: str, available: list[Path]) -> Path | None:
    """El .ani con ese nombre (con o sin .ani, sin importar mayúsculas)."""
    for ani in available:
        if name.lower() in (ani.stem.lower(), ani.name.lower(), folder_name(ani.stem).lower()):
            return ani
    return None


def companion(ani: Path) -> Path | None:
    """El cursor de progreso de un .ani: NAME.progress.ani a su lado, si hay."""
    if ani.stem.lower().endswith(PROGRESS_TAG):
        return None
    for p in ani.parent.iterdir():
        if p.suffix.lower() == ".ani" and p.stem.lower() == (ani.stem + PROGRESS_TAG).lower():
            return p
    return None


def by_name(name: str, available: list[Path], folder: Path) -> Path:
    """Como find_name, pero sale con un error si no hay ese cursor."""
    found = find_name(name, available)
    if found:
        return found
    names = ", ".join(a.stem for a in available) or "none"
    sys.exit(f"No cursor named {name!r} in {folder}. Available: {names}.")


def select(items: list[str], exclude: list[str], folder: Path) -> list[Path]:
    """Los .ani elegidos: nombres de animated/, archivos o carpetas; todos los
    de animated/ si no se nombra ninguno; menos los excluidos."""
    available = ani_files([folder]) if folder.is_dir() else []
    chosen: list[Path] = []
    for item in items or [str(folder)]:
        path = Path(item)
        # A name in animated/ comes first; then a file or folder that exists
        named = find_name(item, available)
        if named:
            chosen.append(named)
        elif path.exists():
            chosen += ani_files([path])
        else:
            chosen.append(by_name(item, available, folder))
    for name in exclude:
        skip = by_name(name, chosen, folder)
        chosen = [a for a in chosen if a != skip]
    # Sin repetir, en el orden dado
    unique: list[Path] = []
    for ani in chosen:
        if ani.resolve() not in [u.resolve() for u in unique]:
            unique.append(ani)
    return unique


def describe(ani: Path) -> str:
    """One line about a cursor: steps, length, sizes, and its theme suffix."""
    try:
        anim = read_ani(ani)
    except SystemExit as err:
        return f"unreadable ({err})"
    first = anim[0][0]
    sizes = sorted({f.width for f in [first, *first.others]})
    total = sum(d for _, d in anim) / 1000
    extra = ", own progress cursor" if companion(ani) else ""
    return (f"{len(anim)} steps, {total:.1f} s, {'/'.join(map(str, sizes))} px{extra}, "
            f"themes named ...{suffix_for(ani)}")


def list_cursors(folder: Path) -> None:
    """Lista los .ani de animated/ (--list)."""
    available = ani_files([folder]) if folder.is_dir() else []
    if not available:
        print(f"No .ani files in {folder}.")
        return
    width = max(len(a.stem) for a in available)
    for ani in available:
        print(f"{ani.stem:{width}}  {describe(ani)}")


def parse_choice(answer: str, available: list[Path]) -> list[Path]:
    """Lee la respuesta del menú: números, rangos (2-4), nombres o «all»."""
    picked: list[Path] = []
    for word in answer.replace(",", " ").split():
        if word.lower() == "all":
            return list(available)
        if "-" in word and all(part.isdigit() for part in word.split("-", 1)):
            lo, hi = map(int, word.split("-", 1))
            numbers = range(lo, hi + 1)
        elif word.isdigit():
            numbers = [int(word)]
        else:
            # Ni número ni rango: un nombre
            picked.append(by_name(word, available, ANIMATED))
            continue
        for n in numbers:
            if not 1 <= n <= len(available):
                sys.exit(f"No cursor number {n}; there are {len(available)}.")
            picked.append(available[n - 1])
    return picked


def choose(candidates: list[Path]) -> list[Path]:
    """Ask which cursors to use, with a numbered menu (--choose)."""
    if not sys.stdin.isatty():
        sys.exit("--choose needs a terminal; name the cursors instead.")
    for i, ani in enumerate(candidates, 1):
        print(f"{i:3}. {ani.stem}  ({describe(ani)})")
    try:
        answer = input("Cursors to convert (numbers, ranges like 2-4, names, or all): ")
    except EOFError:
        answer = ""
    picked = parse_choice(answer, candidates)
    if not picked:
        sys.exit("No cursor chosen.")
    return picked


def main() -> None:
    parser = argparse.ArgumentParser(description=HELP)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("cursors", nargs="*", metavar="CURSOR",
                        help="cursors to convert: names of .ani files in animated/ "
                             "(dinosaur, bibata...), or paths of .ani files or folders "
                             "(default: every .ani in animated/)")
    parser.add_argument("--animated", type=Path, default=ANIMATED,
                        help="folder of the animated cursors (default: animated/)")
    parser.add_argument("-x", "--exclude", action="append", default=[], metavar="CURSOR",
                        help="leave out this cursor (can be repeated)")
    parser.add_argument("--choose", action="store_true",
                        help="choose the cursors from a numbered menu")
    parser.add_argument("--list", action="store_true",
                        help="list the cursors in animated/ and do nothing else")
    parser.add_argument("--orig", type=Path, default=BASE / "pointers/orig",
                        help="folder with the original pointer sets (default: pointers/orig)")
    parser.add_argument("--dist", type=Path, default=BASE / "pointers/dist",
                        help="folder for the new sets (default: pointers/dist)")
    # Instalar y desinstalar se excluyen
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--install", action="store_true",
                       help="also install the new sets for Plasma (~/.local/share/icons, linked from ~/.icons)")
    group.add_argument("--uninstall", action="store_true",
                       help="remove the sets installed by --install; with cursors named, "
                            "only theirs (nothing else is done)")
    args = parser.parse_args()

    if args.list:
        list_cursors(args.animated)
        return
    if args.uninstall:
        uninstall(args.cursors)
        return

    anis = select(args.cursors, args.exclude, args.animated)
    if args.choose:
        anis = choose(anis)
    if not anis:
        sys.exit("No .ani files to convert.")
    # Two files with the same name (a.ani, A.ANI) would share their sets
    suffixes = [suffix_for(a) for a in anis]
    for s in set(suffixes):
        if suffixes.count(s) > 1:
            sys.exit(f"Several .ani files give the suffix {s}; rename one.")

    themes = find_themes(args.orig)
    if not themes:
        sys.exit(f"No pointer sets (index.theme + cursors/) in {args.orig}.")
    # Two sets with the same name would write the same folders: stop before
    # anything is written, and say which sets they are
    names: dict[str, list[Path]] = {}
    for theme in themes:
        names.setdefault(folder_name(theme_name(theme / "index.theme")), []).append(theme)
    clashes = {n: ts for n, ts in names.items() if len(ts) > 1}
    if clashes:
        lines = [f"  {n}: " + ", ".join(str(t.relative_to(args.orig)) for t in ts)
                 for n, ts in clashes.items()]
        sys.exit("Pointer sets with the same name (change the Name= of one in its "
                 "index.theme, or move it out):\n" + "\n".join(lines))
    # Las variantes van aparte, en dist/
    args.dist.mkdir(parents=True, exist_ok=True)
    root = args.dist.resolve()

    failed = 0
    made: set[Path] = set()
    with tempfile.TemporaryDirectory() as tmp:
        for ani, suffix in zip(anis, suffixes):
            # Un .ani dañado no detiene a los demás
            try:
                anim = read_ani(ani)
            except SystemExit as err:
                print(f"skipped {ani.name}: {err}", file=sys.stderr)
                failed += 1
                continue
            first = anim[0][0]
            print(f"{ani.name}: {len(anim)} steps, {first.width}x{first.height}, "
                  f"hotspot {first.xhot},{first.yhot}")

            # El Xcursor se escribe una vez y se copia a cada juego
            cursor_file = Path(tmp) / ani.stem
            write_xcursor(anim, cursor_file)
            roles = {"wait": (cursor_file, anim), "progress": (cursor_file, anim)}

            # Its own progress cursor, if there is one; else the same for both
            prog = companion(ani)
            if prog:
                try:
                    prog_anim = read_ani(prog)
                except SystemExit as err:
                    print(f"  {prog.name} unreadable, {ani.name} used for progress too: {err}",
                          file=sys.stderr)
                    failed += 1
                else:
                    prog_file = Path(tmp) / prog.stem
                    write_xcursor(prog_anim, prog_file)
                    roles["progress"] = (prog_file, prog_anim)
                    f = prog_anim[0][0]
                    print(f"  progress: {prog.name}: {len(prog_anim)} steps, "
                          f"{f.width}x{f.height}, hotspot {f.xhot},{f.yhot}")

            for theme in themes:
                out = make_variant(theme, roles, root, suffix)
                # Two sets with the same name would overwrite each other
                if out in made:
                    sys.exit(f"Two pointer sets are both named {out.name}; rename one.")
                made.add(out)
                if args.install:
                    install(out)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
