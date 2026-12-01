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
not touched. See [Examples](#examples) for the usual commands.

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
four themes were used while making it: KDE's own Breeze Dark and Breeze
Light, from a Plasma release, and two others from their repositories.

```
mkdir -p pointers/orig && cd pointers/orig
curl -LO https://download.kde.org/stable/plasma/6.8.3/breeze-6.8.3.tar.xz
tar -xJf breeze-6.8.3.tar.xz breeze-6.8.3/cursors breeze-6.8.3/LICENSES
rm breeze-6.8.3.tar.xz
git clone https://github.com/keeferrourke/capitaine-cursors.git
git clone https://github.com/Neutrovertido/macOS-monterey-cursor.git
cd ../..
```

KDE signs its releases: the signature is `breeze-6.8.3.tar.xz.sig`, next
to the file, and the keys are in KDE's release keyring,
<https://invent.kde.org/sysadmin/release-keyring>. The same two Breeze
themes are installed with Plasma, in `/usr/share/icons/breeze_cursors` and
`/usr/share/icons/Breeze_Light`; copying those folders into
`pointers/orig/` does as well.

Breeze and macOS Monterey come already built. Capitaine Cursors comes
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
python3 ani2xcursor.py [CURSOR ...] [-x CURSOR] [--choose] [--list]
                       [--orig ORIG] [--dist DIST] [--install | --uninstall]
```

| Option            | What it does                                                         |
| :---------------- | :------------------------------------------------------------------- |
| `CURSOR ...`      | the cursors to convert: names of files in `animated/` (`dinosaur`, `bibata`), or paths of `.ani` files or folders; all of `animated/` if none is given |
| `-x`, `--exclude` | leave out a cursor (can be repeated)                                 |
| `--choose`        | choose the cursors from a numbered menu                              |
| `--list`          | list the cursors in `animated/`, and do nothing else                 |
| `--animated DIR`  | the folder of the cursors (default: `animated/`)                     |
| `--orig ORIG`     | folder with the original themes (default: `pointers/orig`)           |
| `--dist DIST`     | folder for the new themes (default: `pointers/dist`)                 |
| `--install`       | also install the new themes for Plasma                               |
| `--uninstall`     | remove the themes that `--install` installed (only those of the cursors named, if any), and do nothing else |
| `--version`       | show the version                                                     |

### Choosing the cursors

`--list` shows what is in `animated/`:

```
$ python3 ani2xcursor.py --list
bibata     54 steps, 1.8 s, 32/48/64/96 px, themes named ...-bibata
capitaine  23 steps, 0.8 s, 32 px, themes named ...-capitaine
dinosaur   6 steps, 0.8 s, 32 px, themes named ...-dinosaur
```

Then name the ones wanted, in any case and with or without `.ani`, or leave
some out, or pick them from a menu:

```
python3 ani2xcursor.py dinosaur bibata --install
python3 ani2xcursor.py --exclude clock --install
python3 ani2xcursor.py --choose --install
```

The menu takes numbers, ranges such as `2-4`, names, or `all`. With no
cursor named, every `.ani` in `animated/` is converted.

Then choose a theme in System Settings → Appearance → Cursors, or with
`plasma-apply-cursortheme Breeze_Dark-dinosaur`. Launching a program shows
the cursor.

### A progress cursor of its own

By default the same cursor serves as the busy cursor and as the progress
cursor (a program that is starting, or working while it can still be
used). Many sets have a separate one for progress, usually an arrow with
something turning next to it. Put it next to the other, as
`NAME.progress.ani`: the themes of `NAME` take `NAME.ani` as the busy
cursor and `NAME.progress.ani` as the progress cursor.

```
animated/hourglass.ani            busy: the hourglass alone
animated/hourglass.progress.ani   progress: an arrow with the hourglass
```

`--list` shows "own progress cursor" for these, and a `.progress.ani` is
never converted as a cursor of its own.

The name added to the themes is the name of the `.ani` file, with spaces
turned into `_`: `Busy Cat.ani` gives "Breeze Dark-Busy_Cat". Renaming the
file changes it; two files that would give the same name are refused. A
damaged `.ani` is skipped with a message, and the others are still made.

`--install` copies each theme to `~/.local/share/icons` and makes a link to
it in `~/.icons`, because the cursor settings of Plasma 6 look for themes in
`~/.icons` and `/usr/share/icons`, but not in `~/.local/share/icons`.
`--uninstall` removes both, for every theme the script installed, or, with
cursors named (`--uninstall clock`), only for the themes of those. The
script marks the folders it makes with a file `.ani2xcursor`, and it never
replaces or removes a folder without that mark.

### Installed from the RPM

Each release has a signed RPM for Fedora. Import the key, then install:

```
sudo rpm --import RPM-GPG-KEY-py-ani2xcursor
sudo dnf install ./py-ani2xcursor-1.2.0-1.fc45.noarch.rpm
```

The command is then `ani2xcursor`, and it works on the folders
`animated/` and `pointers/` of the current directory (in a copy of the
source, it uses those next to the script). Every file of a release is
signed, with `SHA256SUMS`; see [packaging/RELEASING.md](packaging/RELEASING.md).

Examples
--------

All of them are run in the folder of the project, with the cursors in
`animated/` and the themes in `pointers/orig/`. With the RPM installed,
write `ani2xcursor` instead of `python3 ani2xcursor.py`.

**See which cursors there are**

```
$ python3 ani2xcursor.py --list
dinosaur   6 steps, 0.8 s, 32 px, themes named ...-dinosaur
hourglass  16 steps, 0.7 s, 32/48/64 px, own progress cursor, themes named ...-hourglass
```

**Use the hourglass in every theme, and choose one of them**

```
$ python3 ani2xcursor.py hourglass --install
hourglass.ani: 16 steps, 64x64, hotspot 31,31
  progress: hourglass.progress.ani: 16 steps, 64x64, hotspot 3,3
dist/Breeze_Dark-hourglass  (Breeze Dark-hourglass)
  installed in ~/.local/share/icons/Breeze_Dark-hourglass
  linked from ~/.icons/Breeze_Dark-hourglass
...
$ plasma-apply-cursortheme Breeze_Dark-hourglass
```

Open a program: while it starts, the pointer is an arrow with the
hourglass; while a window is busy, the hourglass alone.

**Convert all the cursors but two**

```
python3 ani2xcursor.py -x clock -x material --install
```

**Pick them from a menu**

```
$ python3 ani2xcursor.py --choose --install
  1. bibata  (54 steps, 1.8 s, 32/48/64/96 px, own progress cursor, themes named ...-bibata)
  2. dinosaur  (6 steps, 0.8 s, 32 px, themes named ...-dinosaur)
  3. hourglass  (16 steps, 0.7 s, 32/48/64 px, own progress cursor, themes named ...-hourglass)
Cursors to convert (numbers, ranges like 2-4, names, or all): 2 3
```

**Use a cursor from another folder**

```
python3 ani2xcursor.py ~/Downloads/"Busy Cat.ani" --install
```

The themes are named after the file: "Breeze Dark-Busy_Cat" and so on.

**Give a cursor its own progress cursor**

```
cp ~/Downloads/working.ani animated/dinosaur.progress.ani
python3 ani2xcursor.py dinosaur --install
```

**Try it without installing anything**

```
python3 ani2xcursor.py dinosaur --dist /tmp/try
```

The new themes are only written to `/tmp/try/`.

**Remove the themes of one cursor, or all of them**

```
python3 ani2xcursor.py --uninstall hourglass
python3 ani2xcursor.py --uninstall
plasma-apply-cursortheme breeze_cursors
```

The last line goes back to Plasma's own cursor, if the theme removed was
the one in use.

Tests
-----

```
python3 tools/test.py
```

runs the tests, each test file in a process of its own and in parallel.
The tests make their own small `.ani` files, and the test of the signing
uses a throwaway key in a temporary folder.

License
-------

GNU General Public License, version 3 or later. See [LICENSE](LICENSE).
The pointer themes are not part of this repository and keep their own
licenses; see [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md).

Nicolas Vaughan, <nicolasvaughan@proton.me>
