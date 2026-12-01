Third-party software
====================

*(Español: [THIRD-PARTY_es.md](THIRD-PARTY_es.md))*

No code of other projects is copied into py-ani2xcursor. The projects
below are the pointer themes it works on, and the ones from which it took
a format or a convention. The themes are not part of this repository: each
one is cloned into `pointers/orig/` and keeps its own license, and the
copies made with the animated cursors stay on the computer where they are
made.

Capitaine Cursors
-----------------

- Author: Keefer Rourke and others; based on the Breeze cursors of KDE.
- Address: <https://github.com/keeferrourke/capitaine-cursors>
- License: GNU LGPL 3 or later.
- Use: another of the themes. `tools/build-capitaine.sh` runs its own
  `build.sh`, unchanged, to build the dark variant. Its configuration files
  for `xcursorgen` were read to know what `tools/xcursorgen.py` must accept.

macOS Monterey cursor
---------------------

- Author: Neutrovertido, made from apple_cursor by ful1e5 (Abdulkaiz
  Khatri), <https://github.com/ful1e5/apple_cursor>.
- Address: <https://github.com/Neutrovertido/macOS-monterey-cursor>
- License: GNU GPL 3.
- Use: another theme, already built, with scalable SVG cursors. It showed
  two things the script had to handle: a cursor role that is only an alias
  of another file (`progress` → `left_ptr_watch`), and the folder
  `cursors_scalable/`.

Breeze (KDE Plasma)
-------------------

- Author: the KDE community.
- Address: <https://invent.kde.org/plasma/breeze>
- License: several, mainly GNU GPL 2 or later (as packaged by Fedora:
  BSD-3-Clause, CC0-1.0, GPL-2.0, GPL-3.0, MIT).
- Use: its two cursor themes, Breeze Dark and Breeze Light, are two of the
  themes the script makes copies of: the built folders
  `cursors/Breeze/Breeze` and `cursors/Breeze_Light/Breeze_Light` of the
  release `breeze-6.8.3.tar.xz`, whose signature (by Bhushan Shah, with
  his key from KDE's release keyring) was checked. They are copied as they
  are, and only the busy and progress cursors are replaced. The cursor
  files name no licence of their own; the repository's are those listed
  above, and the folder `LICENSES/` of the release goes with them in
  `pointers/orig/`. From the same theme, installed on the system, come the
  sizes (24, 36 and 48, drawn at 32, 48 and 64 pixels) and the way of the
  scalable cursors: an SVG of 32 pixels with `nominal_size` 24 and the
  hotspot in pixels of the SVG, listed in `metadata.json`. Only read.
- Before: up to version 1.3.0 a fork of it was used instead, Breeze Dark
  Cursor by polirritmico (<https://github.com/polirritmico/Breeze-Dark-Cursor>,
  GNU GPL 2, and GNU LGPL 3 or later for the cursors). It had the same
  name as the official Breeze Dark, so it was left out.

Xcursor and xcursorgen (X.Org)
------------------------------

- Author: Keith Packard and the X.Org Foundation.
- Address: <https://gitlab.freedesktop.org/xorg/lib/libxcursor>,
  <https://gitlab.freedesktop.org/xorg/app/xcursorgen>
- License: MIT-style (HPND).
- Use: the Xcursor file format, which `ani2xcursor.py` and
  `tools/xcursorgen.py` write, and the input format of `xcursorgen`
  (`size xhot yhot file [delay]`), which `tools/xcursorgen.py` reads. Both
  were written from the formats; no code was copied. The library itself,
  `libXcursor`, served during development to check that it loads the
  cursors made.

Pillow
------

- Author: Jeffrey A. Clark and contributors.
- Address: <https://python-pillow.github.io>
- License: MIT-CMU.
- Use: `tools/xcursorgen.py` and its test read PNG images with it. The main
  script does not need it.

Free animated cursors
---------------------

These `.ani` files were used to test the script. They are not part of the
repository, and they keep their licenses; any of them can go in
`animated/`.

| File in `animated/` | Original                                   | Author                     | License         |
| :------------------ | :----------------------------------------- | :------------------------- | :-------------- |
| `hourglass.ani`, `hourglass.progress.ani` | `wait.ani` and `progress.ani` of [Hackneyed](https://gitlab.com/Enthymeme/hackneyed-x11-cursors), tag 0.9.3, built from its sources | Richard Ferreira | MIT-style (X11) |
| `hourglass-dark.ani`, `hourglass-dark.progress.ani` | the same, built with `DARK_THEME=1` | Richard Ferreira | MIT-style (X11) |
| `capitaine.ani`     | `.windows/busy.ani` of [Capitaine Cursors](https://github.com/keeferrourke/capitaine-cursors) | Keefer Rourke and others | GNU LGPL 3 or later |
| `bibata.ani`        | `Busy.ani` of Bibata Modern Classic, Regular ([Bibata_Cursor](https://github.com/ful1e5/Bibata_Cursor), release v2.0.7) | ful1e5 (Abdulkaiz Khatri) | GNU GPL 3 |
| `macos.ani`         | `Busy.ani` of macOS, Regular ([apple_cursor](https://github.com/ful1e5/apple_cursor), release v2.0.1) | ful1e5 (Abdulkaiz Khatri) | GNU GPL 3 |
| `clock.ani`         | `Ace cursors/Counters/wait clock.ani` of [AceCursors](https://github.com/AceCentre/AceCursors) | Ace Centre | MIT |
| `material.ani`      | `cursors/MaterialLoadingDot.ani` of the [MaterialOS cursor theme](https://github.com/materialos/Cursor-Theme) (branch `windows`) | MaterialOS | CC BY-SA 4.0 |

The progress cursors that go with them, as `NAME.progress.ani`, are
`.windows/working-in-background.ani` of Capitaine and `Work.ani` of Bibata
and of apple_cursor.

Hackneyed publishes no `.ani` ready made. Its two hourglasses were built
from its sources with its own makefile (`make wait.ani progress.ani`, and
again with `DARK_THEME=1`), which needs Inkscape, ImageMagick's MagickWand
and libpng; the Inkscape wrapper of `tools/bin/` was put in `INKSCAPE`.
Nothing of Hackneyed's code is copied into this project.

The files of Bibata and apple_cursor have PNG frames, Bibata's in fourteen
sizes; they are why the script reads PNG frames and several sizes per
frame. Those of apple_cursor declare a width of 65 pixels for images of
96, which showed that the hotspot must be read in pixels of the image,
whatever the declared width.
