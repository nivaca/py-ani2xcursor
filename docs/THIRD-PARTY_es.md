Software de terceros
====================

*(English: [THIRD-PARTY.md](THIRD-PARTY.md))*

py-ani2xcursor no copia código de otros proyectos. Los de abajo son los
temas de punteros con que trabaja y aquellos de los que tomó un formato o
una convención. Los temas no forman parte de este repositorio: cada uno se
clona en `pointers/orig/` y conserva su licencia, y las copias hechas con
los cursores animados se quedan en la computadora donde se hacen.

Breeze Dark Cursor
------------------

- Autor: polirritmico, a partir de los cursores Breeze de KDE (Ken Vermette
  y el KDE Visual Design Group).
- Dirección: <https://github.com/polirritmico/Breeze-Dark-Cursor>
- Licencia: GNU GPL 2 (`COPYING`), y GNU LGPL 3 o posterior para los
  cursores (`COPYING-ICONS`).
- Uso: uno de los tres temas de los que el script hace copias. Su tema
  construido (`Breeze_Dark/`) se copia tal cual, y solo se cambian
  los cursores de espera y de progreso.

Capitaine Cursors
-----------------

- Autor: Keefer Rourke y otros; basado en los cursores Breeze de KDE.
- Dirección: <https://github.com/keeferrourke/capitaine-cursors>
- Licencia: GNU LGPL 3 o posterior.
- Uso: otro de los tres temas. `tools/build-capitaine.sh` corre su propio
  `build.sh`, sin cambios, para construir la variante oscura. Sus archivos
  de configuración para `xcursorgen` se leyeron para saber qué debía
  aceptar `tools/xcursorgen.py`.

macOS Monterey cursor
---------------------

- Autor: Neutrovertido, hecho a partir de apple_cursor de ful1e5 (Abdulkaiz
  Khatri), <https://github.com/ful1e5/apple_cursor>.
- Dirección: <https://github.com/Neutrovertido/macOS-monterey-cursor>
- Licencia: GNU GPL 3.
- Uso: el tercer tema, ya construido y con cursores SVG escalables. Mostró
  dos cosas que el script tenía que resolver: un rol de cursor que es solo
  un alias de otro archivo (`progress` → `left_ptr_watch`) y la carpeta
  `cursors_scalable/`.

Breeze (KDE Plasma)
-------------------

- Autor: la comunidad KDE.
- Dirección: <https://invent.kde.org/plasma/breeze>
- Licencia: varias, sobre todo GNU GPL 2 o posterior (según el paquete de
  Fedora: BSD-3-Clause, CC0-1.0, GPL-2.0, GPL-3.0, MIT).
- Uso: solo leído, en el tema instalado en el sistema
  (`/usr/share/icons/breeze_cursors`). De ahí salen los tamaños (24, 36 y
  48, dibujados a 32, 48 y 64 píxeles) y la forma de los cursores
  escalables: un SVG de 32 píxeles con `nominal_size` 24 y el punto activo
  en píxeles del SVG, listados en `metadata.json`.

Xcursor y xcursorgen (X.Org)
----------------------------

- Autor: Keith Packard y la X.Org Foundation.
- Dirección: <https://gitlab.freedesktop.org/xorg/lib/libxcursor>,
  <https://gitlab.freedesktop.org/xorg/app/xcursorgen>
- Licencia: de tipo MIT (HPND).
- Uso: el formato de archivo Xcursor, que escriben `ani2xcursor.py` y
  `tools/xcursorgen.py`, y el formato de entrada de `xcursorgen`
  (`tamaño xhot yhot archivo [retardo]`), que lee `tools/xcursorgen.py`.
  Los dos se escribieron a partir de los formatos; no se copió código. La
  biblioteca, `libXcursor`, sirvió durante el desarrollo para comprobar que
  carga los cursores hechos.

Pillow
------

- Autor: Jeffrey A. Clark y colaboradores.
- Dirección: <https://python-pillow.github.io>
- Licencia: MIT-CMU.
- Uso: `tools/xcursorgen.py` y su prueba leen con ella las imágenes PNG. El
  script principal no la necesita.
