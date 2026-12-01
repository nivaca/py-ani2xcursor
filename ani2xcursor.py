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
import configparser
import json
import re
import shutil
import struct
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

if sys.version_info < (3, 14):
    sys.exit("ani2xcursor needs Python 3.14 or later.")

# Texto de --help (en inglés, para la interfaz)
HELP = """\
Convert Windows animated cursors (.ani) into animated Xcursors (the format
KDE Plasma uses). For each .ani, every pointer set found in pointers/orig
gets a copy in pointers/dist, named after the .ani ("Breeze Dark-dinosaur"
for dinosaur.ani), with that cursor as the busy and progress cursors."""

__version__ = "1.1.0"

HERE = Path(__file__).resolve().parent

# Por omisión se leen todos los .ani de esta carpeta
ANIMATED = HERE / "animated"

# Archivo que marca una carpeta como hecha por este script
MARKER = ".ani2xcursor"

# Where KDE looks for the user's own cursor themes
ICONS = Path.home() / ".local/share/icons"

# Plasma's cursor settings only list themes in ~/.icons and /usr/share/icons,
# so each installed set also gets a link there
LEGACY = Path.home() / ".icons"

# Tamaño nominal -> factor de escala, como en Breeze (24 = imagen de 32 px)
SIZES = {24: 1.0, 36: 1.5, 48: 2.0}

# Nominal size of the SVG frames: drawn at 32 px for size 24, as Breeze does
SVG_NOMINAL = 24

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


def decode_icon(data: bytes) -> Frame:
    """Lee un archivo ICO/CUR y devuelve su imagen más grande."""
    _reserved, kind, count = struct.unpack_from("<HHH", data)
    best = None
    for i in range(count):
        w, h, _c, _r, hx, hy, size, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
        w, h = w or 256, h or 256
        if best is None or w * h > best[0] * best[1]:
            best = (w, h, hx, hy, size, offset)
    w, h, hx, hy, size, offset = best
    # En un .ico (tipo 1) esos campos no son el punto activo
    if kind != 2:
        hx = hy = 0
    payload = data[offset : offset + size]
    if payload.startswith(b"\x89PNG"):
        sys.exit("PNG frames inside the .ani are not supported.")
    return decode_dib(payload, hx, hy)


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


def scale(frame: Frame, factor: float) -> Frame:
    """Scale by nearest neighbour, to keep the pixel-art look."""
    w, h = round(frame.width * factor), round(frame.height * factor)
    pixels = [
        frame.pixels[int(y / factor) * frame.width + int(x / factor)]
        for y in range(h)
        for x in range(w)
    ]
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
    for nominal, factor in SIZES.items():
        for frame, delay in anim:
            f = scale(frame, factor)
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


def frame_svg(frame: Frame) -> str:
    """Un cuadro como SVG: un rectángulo por cada tramo de píxeles iguales."""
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
            "nominal_size": SVG_NOMINAL,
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


def make_variant(theme: Path, cursor_file: Path, anim, root: Path, suffix: str) -> Path:
    """Crea la variante de un juego con un cursor, junto a las demás en root."""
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

    (out / MARKER).write_text(f"Made by ani2xcursor.py from {theme}\n", encoding="utf-8")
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


def uninstall() -> None:
    """Remove every set this script installed, and its link in ~/.icons."""
    # Solo las carpetas con la marca; nada más se toca
    ours = sorted(p.parent for p in ICONS.glob(f"*/{MARKER}")) if ICONS.is_dir() else []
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
            # .ani o .ANI, en orden alfabético
            found += sorted(p for p in path.iterdir() if p.suffix.lower() == ".ani")
        elif path.is_file():
            found.append(path)
        else:
            sys.exit(f"{path}: no such file or folder.")
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=HELP)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("ani", nargs="*", type=Path,
                        help=".ani files, or folders holding them (default: animated/)")
    parser.add_argument("--orig", type=Path, default=HERE / "pointers/orig",
                        help="folder with the original pointer sets (default: pointers/orig)")
    parser.add_argument("--dist", type=Path, default=HERE / "pointers/dist",
                        help="folder for the new sets (default: pointers/dist)")
    # Instalar y desinstalar se excluyen
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--install", action="store_true",
                       help="also install the new sets for Plasma (~/.local/share/icons, linked from ~/.icons)")
    group.add_argument("--uninstall", action="store_true",
                       help="remove the sets installed by --install "
                            "(nothing else is done)")
    args = parser.parse_args()

    if args.uninstall:
        uninstall()
        return

    anis = ani_files(args.ani or [ANIMATED])
    if not anis:
        sys.exit(f"No .ani files in {', '.join(map(str, args.ani or [ANIMATED]))}.")
    # Two files with the same name (a.ani, A.ANI) would share their sets
    suffixes = [suffix_for(a) for a in anis]
    for s in set(suffixes):
        if suffixes.count(s) > 1:
            sys.exit(f"Several .ani files give the suffix {s}; rename one.")

    themes = find_themes(args.orig)
    if not themes:
        sys.exit(f"No pointer sets (index.theme + cursors/) in {args.orig}.")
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
            for theme in themes:
                out = make_variant(theme, cursor_file, anim, root, suffix)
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
