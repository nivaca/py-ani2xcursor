Changelog
=========

*(Español: [CHANGELOG_es.md](CHANGELOG_es.md))*

## 1.2.0 (2026-12-01)

The first release, signed and with an RPM.

- Choose the cursors to convert: by name (`ani2xcursor dinosaur bibata`),
  leaving some out (`--exclude`), or from a numbered menu (`--choose`).
  `--list` shows the cursors in `animated/`, with their frames, length,
  sizes and the name their themes get.
- `--uninstall` takes names too, and then removes only those cursors'
  themes.
- Every `.ani` in `animated/` gives its own copy of each pointer theme,
  named after the file (`dinosaur.ani` gives "Breeze Dark-dinosaur").
- Newer `.ani` files are read: PNG frames, in one or several sizes. Each
  size of the cursor is made from the closest image; larger ones are
  reduced by averaging, and smooth frames go into the SVG cursors as
  embedded PNG.
- A damaged `.ani` is skipped, and two files that would give the same
  name are refused.
- Installed from the RPM, the command `ani2xcursor` works on the folders
  `animated/` and `pointers/` of the current directory.
- The project is now called py-ani2xcursor (it was py-ani2xcursor-dino).

## 1.0.0 (2026-12-01)

First version, published without a release: `dinosaur.ani` as the busy and
progress cursors of a "-dino" copy of each pointer theme, as Xcursor and
as Plasma 6 SVG cursors, with `--install` and `--uninstall`.
