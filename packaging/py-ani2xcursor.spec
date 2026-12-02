# py-ani2xcursor, which turns animated Windows cursors into KDE Plasma cursors.
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the
# Free Software Foundation, either version 3 of the License, or (at your
# option) any later version. This program is distributed WITHOUT ANY
# WARRANTY; see the LICENSE file, or <https://www.gnu.org/licenses/>.
#
# Build with packaging/build-rpm.sh, which makes the source tarball.

Name:           py-ani2xcursor
Version:        1.3.1
Release:        1%{?dist}
Summary:        Turn animated Windows cursors (.ani) into KDE Plasma cursor themes

License:        GPL-3.0-or-later
URL:            https://github.com/nivaca/py-ani2xcursor
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch

# El script solo usa la biblioteca estándar de Python 3.14 o posterior
BuildRequires:  python3 >= 3.14
# For %%check: the test of tools/xcursorgen.py reads PNG with Pillow
BuildRequires:  python3-pillow
Requires:       python3 >= 3.14

%description
py-ani2xcursor turns animated Windows cursors (.ani) into animated cursors
for KDE Plasma: Xcursor files, and the SVG cursors of Plasma 6. For each
cursor chosen, it makes a copy of every pointer theme given, where the busy
and progress cursors are the animated one, and can install those copies
for the user. Old and new .ani files are read (bitmaps or PNG frames, in
one or several sizes).

The command, ani2xcursor, works in the current folder: the cursors go in
animated/, the original themes in pointers/orig/, and the new themes are
written to pointers/dist/.

%prep
%autosetup -n %{name}-%{version}

%build
# Nada que compilar

%install
install -Dpm 0755 ani2xcursor.py %{buildroot}%{_bindir}/ani2xcursor

%check
# Las pruebas en paralelo, un proceso por archivo, como tools/test.py
%{python3} tools/test.py

%files
%license LICENSE
%doc README.md README_es.md CHANGELOG.md CHANGELOG_es.md
%doc docs/DESCRIPTION.md docs/DESCRIPCIÓN_es.md docs/THIRD-PARTY.md docs/THIRD-PARTY_es.md
%{_bindir}/ani2xcursor

%changelog
* Wed Dec 02 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 1.3.1-1
- KDE's own Breeze Dark and Breeze Light in place of the Breeze Dark Cursor
  fork; two pointer sets with the same name refused before anything is written;
  releases on GitHub only.

* Tue Dec 01 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 1.3.0-1
- A progress cursor of its own for each animated cursor (NAME.progress.ani); the
  free hourglass of Hackneyed among the cursors listed.

* Tue Dec 01 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 1.2.0-1
- First packaged release: choose the cursors to convert (by name,
  --exclude, --choose, --list), any number of .ani in animated/, PNG
  frames in several sizes, and --uninstall by cursor.
