How py-ani2xcursor was made
===========================

py-ani2xcursor turns animated Windows cursors (`.ani`) into animated
cursors for KDE Plasma on Linux, and puts each of them, as the busy and
progress cursors, into copies of existing pointer themes, named after the
cursor. Nicolas Vaughan made it on 1 December 2026, in one day. It began
with a single cursor, the walking dinosaur of the old Windows themes,
which I wanted to see again on my own desktop, and was first called
py-ani2xcursor-dino. Here I explain how it was made, in twelve stages.

It is free software, under the GNU General Public License, version 3 or
later. The script uses only the standard library of Python; the helper
that stands in for `xcursorgen` uses Pillow (MIT-CMU). The pointer themes
it works on keep their own licenses (GNU GPL 2 and 3, GNU LGPL 3), and are
not part of it.

Nicolas Vaughan is Associate Professor of Literature at the School of Arts
and Humanities of the Universidad de los Andes, Bogotá, Colombia.

1. A first conversion
---------------------

An `.ani` is a RIFF file: a header (`anih`) with the number of frames and
steps and the default time of each, an optional list of times (`rate`) and
of the order of the frames (`seq `), and a list of frames, each a whole
`.cur` file. The dinosaur has six frames of 32 by 32 pixels, in 16 colours
with a palette, and an AND mask for the transparency. I wrote the reader
by hand, as the format is small, and also the decoder of the bitmaps, for
1, 4, 8, 24 and 32 bits. Pillow could read a `.cur`, but not the hotspot,
and I wanted the script to need nothing beyond Python.

On Linux, the format to write is Xcursor: a table of images, each with its
nominal size, its hotspot and its delay, and the pixels in ARGB with the
alpha premultiplied. Two questions came up. The first was the size. The
Breeze themes give the nominal size 24 to an image of 32 pixels, 36 to one
of 48, and 48 to one of 64; I followed them, and scaled the dinosaur by
nearest neighbour, so that it stays pixel art and is not blurred. The
second was the pixels that Windows inverts (mask on and colour not black),
which ARGB can't express; they are drawn black. The dinosaur turned out to
have none.

To check the result I decoded the Xcursor again and drew all its frames in
one picture, and loaded the file with `libXcursor`, the library that reads
cursors on Linux: six frames at each of the three sizes.

2. A copy of each theme, with "-dino"
-------------------------------------

The cursor had to go into the pointer themes in `pointers/`. I chose to
make a new theme from each one, not to change them: the originals are git
clones, and this way both can be chosen in Plasma. The dinosaur replaces
two roles, the busy cursor (`wait`) and the cursor of a program that is
starting (`progress`), with their aliases (`watch`, `half-busy`,
`left_ptr_watch` and the names in hexadecimal that some toolkits use).

The new theme takes its name from the old one with `-dino` at the end, and
so do all its translations in `index.theme`: otherwise Plasma, in Spanish,
would have shown the copy of Breeze Dark as "Brisa oscuro", the same as the
original. A file `.ani2xcursor` marks every folder the script makes, and
the script only replaces or removes folders with that mark.

3. Building Capitaine without xcursorgen
----------------------------------------

The second theme, Capitaine Cursors, came only as sources: SVG drawings
and a `build.sh` that renders them with Inkscape and joins the images with
`xcursorgen`. Inkscape is here as an AppImage, but `xcursorgen` is not
installed, and installing it needs administrator rights. So I wrote a
stand-in, `tools/xcursorgen.py`, which reads the same configuration
(`size xhot yhot file [delay]`) and writes the same Xcursor file, and a
script, `tools/build-capitaine.sh`, that runs Capitaine's own `build.sh`
with the stand-in and a small Inkscape wrapper first in the `PATH`.

The build failed twice before it worked. The first time, the folder was
moved while the build was running, and `build.sh` keeps its paths as they
were when it started, so every drawing was looked for in the old place.
The second time the cause was subtler: `build.sh` asks `inkscape -V` for
its version, to know whether to export with `-e` or `-o`, and the AppImage
prints a line of advice before the version. My wrapper removed that line,
but the `inkscape` that came first in the `PATH` was another wrapper of
mine, in `~/bin`, which did not; `build.sh` saw no version, left out `-o`,
and Inkscape only opened each drawing without exporting it. Now the
stand-ins always go first. The build also checks at the end that some
cursors were made, since `build.sh` does not stop on these errors.

Capitaine has a dark and a white variant. I kept only the dark one, and
removed the white one from the sources as well.

4. macOS Monterey and the scalable cursors
------------------------------------------

The third theme, macOS Monterey, came already built, but in two ways that
the script did not yet handle. Its `progress` is a link to a file of its
own, `left_ptr_watch`, to which other names point; replacing `progress`
alone would have left the Mac spinner under those names. Now every role
and every alias is made again: the role as a file, the aliases as links to
it.

It also has `cursors_scalable/`, the SVG cursors of Plasma 6, which Plasma
uses before the Xcursor files when they exist. The dinosaur had to be
there too. The installed Breeze showed how: an SVG of 32 pixels per frame,
with `nominal_size` 24 and the hotspot in pixels of the SVG, all listed in
a `metadata.json`. Each frame of the dinosaur is written as an SVG of small
rectangles, one per run of equal pixels in a row, with `crispEdges`, so that
it is sharp at any size.

5. Original themes apart, and installation
------------------------------------------

The originals went to `pointers/orig/` and the copies to `pointers/dist/`;
the folder of each copy is named after the theme, not after its folder,
because Capitaine builds into a folder called only `dark`. Then came
`--install` and `--uninstall`. The first version copied the themes into
`~/.local/share/icons`, and the cursor library found them, but Plasma did
not list them. Following `plasma-apply-cursortheme` with `strace` showed
why: the cursor settings of Plasma 6.8 read `~/.icons` and
`/usr/share/icons`, not `~/.local/share/icons`. My other themes already
had a link in `~/.icons` to their folder in `~/.local/share/icons`, so
`--install` now does the same, and `--uninstall` removes the link (only if
it points to a folder of the script) and the folder. If the theme removed
is the active one, it says so.

6. Tests and publication
------------------------

The dinosaur is copyright of Microsoft, and so are the themes made with
it. The repository therefore has the scripts only: the `.ani`, the
original themes and the copies are left out, and the README tells how to
clone the three themes. For the same reason the tests do not use the
dinosaur, but make their own small `.ani` files in 4 bits. Writing them
found two mistakes, both in the tests and not in the script: I had read
the order of the colours in the palette backwards, and my first test file
had colour under the mask, which the script rightly drew black as an
inverted pixel. That case got a test of its own.

7. Any animated cursor
----------------------

Until then the script took one file, `dinosaur.ani`, and the suffix
`-dino` was written in the code. When the cursors moved to a folder of
their own, `animated/`, it made sense to take all of them: the script now
reads every `.ani` there (or the files and folders given), and each one
gives its own copy of every theme. The suffix comes from the name of the
file, with spaces turned into `_`, so `dinosaur.ani` gives "Breeze
Dark-dinosaur", and renaming the file is the way to choose another name.
The project lost the "-dino" of its name at the same time.

Two cases needed a rule. A damaged `.ani` should not stop the others, so
it is skipped with a message, and the script ends with an error only after
making the rest. And two files whose names give the same suffix
(`Busy Cat.ani` and `Busy_Cat.ani`) would write over each other's themes,
so the script refuses them before doing anything. My first test of that
rule used `dino.ani` and `DINO.ani`, and it failed: those give `-dino` and
`-DINO`, which are different names, and the script was right to accept
them. The converted cursor is no longer left next to the `.ani`, but in a
temporary folder. The cursors made from the dinosaur are the same, byte
for byte, as before; only the names changed.

8. Free cursors, and PNG frames
-------------------------------

To try it with other waiting cursors I looked for ones under free
licences, since the old Windows ones are not: the busy cursors of
Capitaine, of Bibata and of apple_cursor, a clock of AceCursors and a
loading dot of MaterialOS. A free hourglass I did not find ready; the one
of the Hackneyed theme exists only as sources.

Bibata and apple_cursor were the test that mattered, because their `.ani`
files are of the newer kind: each frame is a PNG image, and Bibata keeps
fourteen sizes of every frame, from 16 to 96 pixels. The script stopped
at the first PNG. It now decodes them itself, with `zlib` and the five
filters of the format, so that it still needs nothing beyond Python. Each
frame keeps all its sizes, and every size of the cursor is made from the
closest one: for Bibata, the images of 32, 48 and 64 pixels are used as
they are. A larger image is reduced by averaging its pixels, with the
colour weighted by the alpha so that the edges get no dark fringe, and a
smaller one is still enlarged by nearest neighbour, as the dinosaur needs.
A smooth frame would make thousands of rectangles in the SVG, so a frame
with partial transparency, or with too many runs, goes into the SVG as an
embedded PNG; and the nominal size of an SVG frame is now three quarters
of its width, the rule of Breeze, so a frame of 96 pixels gets 72.

One mistake came from reading the format too cleverly. apple_cursor
declares a width of 65 pixels for images of 96, and I took the hotspot to
be in those 65 pixels and scaled it to 96, which put it at 47,47. Drawing
the frames showed the spinner in the upper left part of the image, around
32,32: the hotspot was right as it was, and the declared width means
nothing. It is now read in pixels of the image, always.

9. Choosing the cursors, and a release
--------------------------------------

With six cursors in `animated/`, converting all of them every time made
eighteen themes, when one or two were wanted. The cursors can now be
chosen: by name (`ani2xcursor dinosaur bibata`, in any case, with or
without `.ani`), by leaving some out (`--exclude clock`), or from a
numbered menu (`--choose`) that takes numbers, ranges, names or `all`.
`--list` shows each cursor with its frames, its length, its sizes and the
name its themes will get, so the names are known before choosing. A name
of `animated/` is looked for before a path, so that a file of the same
name in the current folder does not take its place. `--uninstall` takes
names as well: the marker of each theme now records its cursor, and the
older markers, which do not, are matched by the end of the folder name.

The menu needs a terminal, and it stops with a message when there is none,
rather than waiting for an answer that cannot come. I tried it through a
pseudo-terminal made with Python's `pty` module, since `script` is not
installed here.

This version is also the first release. It follows the rules of my other
projects: an RPM, signed with the key of all of them and checked with
`rpmkeys` in a database that holds only the published key; the source as
`.tar.gz` and `.zip`; a detached signature of every file and of
`SHA256SUMS`, checked with `gpg` in a temporary home that holds only that
key; and a signed tag. `tools/release.py` does it all and publishes on
GitHub and on Codeberg, through Codeberg's API. Installed from the RPM,
the script is `/usr/bin/ani2xcursor`, where there is no `animated/` beside
it, so it then works on the folders of the current directory.

10. A progress cursor, and an hourglass
---------------------------------------

Until 1.2.0 one cursor served for both roles. That suits the dinosaur, but
most sets draw the two apart: a busy cursor alone, and for progress an
arrow with the busy sign next to it, since the program can still be used.
Bibata, apple_cursor and Capitaine all ship such a second file. I did not
want a new option for it, so it goes by name: `NAME.progress.ani`, next to
`NAME.ani`, is the progress cursor of `NAME`'s themes. A folder never
gives it as a cursor of its own, `--list` shows which cursors have one,
and if it cannot be read the busy cursor serves for both, with an error at
the end, as for a damaged `.ani`.

The other addition is a real hourglass, which I had looked for in vain.
The Hackneyed theme of Richard Ferreira, after the cursors of Windows 3.x,
has one under an MIT-style licence, but only as sources: drawings for
Inkscape and two small programs in C that make the `.cur` and `.ani`
files. Its makefile built `wait.ani` and `progress.ani` in under a minute,
once Inkscape was given through my wrapper (the same problem with
`inkscape -V` as in stage 3), and again with `DARK_THEME=1` for the dark
variant. The four files came out with the same size, which looked like a
fault; they are different, only uncompressed bitmaps of the same number of
frames and sizes. The hourglass turns fast and stops a quarter of a second
on its fifth frame, as Hackneyed wants; the script keeps those times.

Last, the READMEs got a section of examples, the commands of every day
with what they print. I ran each of them in a home folder made for it
before writing it down, so the output shown is the real one.

11. KDE's own Breeze
--------------------

Until then the dark Breeze theme in `pointers/orig/` was a fork,
polirritmico's Breeze Dark Cursor, and Plasma's own was only read, for
its sizes. I wanted the official one, so I took it from KDE: the release
`breeze-6.8.3.tar.xz` holds both cursor themes already built, Breeze Dark
and Breeze Light, with their SVG cursors. Its checksum matched, and its
signature was good, by Bhushan Shah, Plasma's release manager, with his
key taken from KDE's own release keyring rather than from a key server,
in a temporary keyring. The two themes are, file by file, the ones Fedora
installs.

They brought out a fault. The official dark theme is called "Breeze
Dark", like the fork, and two sets with one name write the same folders.
The script did notice it, but only after the second set had replaced the
copy of the first. Now every name is checked before anything is written,
and the message names both sets. The fork, a recolouring of the same
cursors, was then left out.

12. GitHub only
---------------

Up to 1.3.0 every release went to GitHub and to Codeberg. From 1.3.1 it
goes to GitHub only: `tools/release.py` lost its Codeberg steps and
options, and `tools/codeberg.py` was deleted. The repository on Codeberg
is no longer kept up to date. Version 1.3.1 also brings the
changes of stage 11: KDE's own Breeze themes, and the check of names
before anything is written.

Testing
-------

There are 26 tests, in three files, run in parallel by `tools/test.py`,
each file in a process of its own. They check the reading of the `.ani`
(frames, hotspot, times, `seq ` and `rate`, palette, mask and inverted
pixels, and a file that is not an `.ani`), PNG frames with every filter
and with a palette, frames with several sizes and the choice among them,
the reduction by averaging, the Xcursor written at each size, the
premultiplied alpha, the SVG frames (as rectangles and as embedded PNG)
and their `metadata.json`, and the stand-in for `xcursorgen`. Others check
the choice of cursors (names, exclusions, repeated names, unknown names,
the answers of the menu, `--list`, and `--choose` without a terminal), and
the packaging: the same version in the script, the spec, the changelogs
and the description, the published key against the pinned one, and the
signing of a release with a throwaway key in a temporary `GNUPGHOME`,
which must fail with any other public key. The rest is tested on small
themes made in the test: the copies and their names with translations, the
roles and aliases, a role that was a link, the scalable cursors, a theme
with only sources, running twice, a foreign folder that must not be
removed, a folder of several `.ani` files (one of them damaged, two giving
the same suffix), installing and uninstalling in a home folder made for
the test, all or by cursor, and a cursor with its own progress cursor
(used for that role only, never converted alone, and replaced by the busy
cursor when it is damaged), and two sets with the same name, refused
before anything is written.

Besides the tests, the frames were drawn and looked at, `libXcursor`
loaded every cursor made at every size, Inkscape rendered the SVG frames,
the cursor made by the stand-in for Capitaine was compared byte for byte
with a second run, and the three themes were installed and chosen in
Plasma 6.8. The six cursors of stage 8 were drawn frame by frame, with
their hotspots, and all eighteen themes made from them were loaded by
`libXcursor` at every size. The progress cursors and the two hourglasses
were drawn frame by frame too. The RPM was built and its `%check` ran all
the tests. The project has 12 files of code, about 2,200 lines.
