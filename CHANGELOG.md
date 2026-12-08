Changelog
=========

*(Español: [CHANGELOG_es.md](CHANGELOG_es.md))*

## Unreleased

- The release script (`tools/release.py`) makes the tag with
  nicolasvaughan@proton.me, the address of the signing key, as the
  tagger's, so that GitHub shows the tag as verified; the commits keep
  their own address.

## 1.3.1 (2026-12-01)

- KDE's own Breeze Dark and Breeze Light, from the signed Plasma release,
  replace polirritmico's Breeze Dark Cursor among the themes used; the
  README tells how to get them.
- Two pointer sets with the same name are refused before anything is
  written, and the message says which sets they are. Before, the second
  had already replaced the first one's copy when the script stopped.
- Releases are published on GitHub only; the Codeberg repository is no
  longer kept up to date.

## 1.3.0 (2026-12-01)

- An animated cursor can have a progress cursor of its own: if
  `animated/` has `NAME.progress.ani` next to `NAME.ani`, the themes of
  `NAME` take it as the progress cursor (an arrow with something turning),
  and `NAME.ani` stays the busy cursor. Without it, `NAME.ani` serves for
  both, as before. `--list` says which cursors have one, and such a file is
  never converted as a cursor of its own. If it can't be read, the busy
  cursor is used for both, and the run ends with an error.
- The free cursors known to work, in `docs/THIRD-PARTY.md`, now include the
  hourglass of Hackneyed (built from its sources) and the progress cursors
  of Bibata, apple_cursor and Capitaine.
- The READMEs have a section of examples: listing the cursors, using one
  or several, leaving some out, the menu, a cursor from another folder, a
  progress cursor of its own, trying without installing, and uninstalling.
- Making a release turns on the releases of the Codeberg repository first,
  which are off in a repository created through the API.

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
