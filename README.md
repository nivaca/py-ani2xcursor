py-ani2xcursor
==============

*(Español: [README_es.md](README_es.md))*

py-ani2xcursor turns animated Windows cursors (`.ani`) into animated
cursors for Linux, in the formats KDE Plasma reads, and puts each of them
into copies of existing pointer themes. It began with one cursor, the
walking dinosaur of the old Windows themes, but it works with any `.ani`.

The cursors go in the folder `animated/`. For each `.ani` there, and for
every pointer theme it finds, the script makes a copy of the theme whose
name ends in the name of the `.ani`: with `dinosaur.ani`, "Breeze Dark"
becomes "Breeze Dark-dinosaur". In that copy the busy cursor (`wait`) and
the cursor of a program that is starting (`progress`) become the animated
cursor. The other cursors stay as they were, and the original themes are
not touched.

The cursor is written twice:

- as an Xcursor file, the classic format of X11 and Wayland, at the three
  sizes Breeze uses (24, 36 and 48, from images of 32, 48 and 64 pixels),
  scaled without smoothing so the pixel art stays sharp;
- as SVG frames with their `metadata.json`, the scalable cursors of
  Plasma 6, when the theme has them (`cursors_scalable/`). In pixel art
  each pixel is a square, so the cursor stays sharp at any size; a smooth
  drawing goes inside the SVG as a PNG image.

The frame order, the time of each frame and the point that clicks (the
hotspot) come from the `.ani`. Both kinds of `.ani` are read: the old ones,
with small bitmaps, and the newer ones, whose frames are PNG images, often
in several sizes. When a frame has several sizes, each size of the cursor
is made from the closest one; a larger image is reduced by averaging, so
smooth drawings stay smooth, and a smaller one is enlarged without
smoothing, so pixel art stays sharp.

No `.ani` file is part of this repository. Most of the old animated
cursors, the dinosaur among them, are copyright of Microsoft, and so are
the themes built from them; put your own copies of the files in
`animated/`. Free animated cursors that work well with it are listed in
[docs/THIRD-PARTY.md](docs/THIRD-PARTY.md).

Requirements
------------

- Python 3.14 or later. The script uses only the standard library.
- To build Capitaine Cursors from its sources (see below): Inkscape, `bc`,
  and Pillow for `tools/xcursorgen.py`, which stands in for `xcursorgen`
  when it is not installed.

Setting up
----------

The pointer themes go in `pointers/orig/`, and the new themes are written
to `pointers/dist/`. Both folders are left out of the repository. These
three themes were used while making it:

```
mkdir -p pointers/orig && cd pointers/orig
git clone https://github.com/polirritmico/Breeze-Dark-Cursor.git
git clone https://github.com/keeferrourke/capitaine-cursors.git
git clone https://github.com/Neutrovertido/macOS-monterey-cursor.git
cd ../..
```

Breeze Dark and macOS Monterey come already built. Capitaine Cursors comes
as sources only, and must be built first (it takes some minutes):

```
tools/build-capitaine.sh
```

This runs Capitaine's own `build.sh` for its dark variant only. If
`xcursorgen` is not installed, `tools/xcursorgen.py` takes its place. The
Inkscape AppImage in `~/AppImages/inkscape.appimage` is used if it exists,
and the system's Inkscape if not.

Any other theme with an `index.theme` and a `cursors/` folder can go in
`pointers/orig/` as well. A theme that has only its sources is skipped,
with a message.

Use
---

```
python3 ani2xcursor.py [ANI ...] [--orig ORIG] [--dist DIST] [--install | --uninstall]
```

| Option        | What it does                                                          |
| :------------ | :-------------------------------------------------------------------- |
| `ANI ...`     | `.ani` files, or folders holding them (default: `animated/`)          |
| `--orig ORIG` | folder with the original themes (default: `pointers/orig`)            |
| `--dist DIST` | folder for the new themes (default: `pointers/dist`)                  |
| `--install`   | also install the new themes for Plasma                                |
| `--uninstall` | remove the themes that `--install` installed, and do nothing else     |
| `--version`   | show the version                                                      |

So, usually:

```
python3 ani2xcursor.py --install
```

and then choose a theme in System Settings → Appearance → Cursors, or with
`plasma-apply-cursortheme Breeze_Dark-dinosaur`. Launching a program shows
the cursor.

The name added to the themes is the name of the `.ani` file, with spaces
turned into `_`: `Busy Cat.ani` gives "Breeze Dark-Busy_Cat". Renaming the
file changes it; two files that would give the same name are refused. A
damaged `.ani` is skipped with a message, and the others are still made.

`--install` copies each theme to `~/.local/share/icons` and makes a link to
it in `~/.icons`, because the cursor settings of Plasma 6 look for themes in
`~/.icons` and `/usr/share/icons`, but not in `~/.local/share/icons`.
`--uninstall` removes both, for every theme the script installed. The
script marks the folders it makes with a file `.ani2xcursor`, and it never
replaces or removes a folder without that mark.

Tests
-----

```
python3 tools/test.py
```

runs the tests, each test file in a process of its own and in parallel.
The tests make their own small `.ani` files.

License
-------

GNU General Public License, version 3 or later. See [LICENSE](LICENSE).
The pointer themes are not part of this repository and keep their own
licenses; see [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md).

Nicolas Vaughan, <nicolasvaughan@proton.me>
