Software de terceros
====================

*(English: [THIRD-PARTY.md](THIRD-PARTY.md))*

py-ani2xcursor no copia código de otros proyectos. Los de abajo son los
temas de punteros con que trabaja y aquellos de los que tomó un formato o
una convención. Los temas no forman parte de este repositorio: cada uno se
clona en `pointers/orig/` y conserva su licencia, y las copias hechas con
los cursores animados se quedan en la computadora donde se hacen.

Capitaine Cursors
-----------------

- Autor: Keefer Rourke y otros; basado en los cursores Breeze de KDE.
- Dirección: <https://github.com/keeferrourke/capitaine-cursors>
- Licencia: GNU LGPL 3 o posterior.
- Uso: otro de los temas. `tools/build-capitaine.sh` corre su propio
  `build.sh`, sin cambios, para construir la variante oscura. Sus archivos
  de configuración para `xcursorgen` se leyeron para saber qué debía
  aceptar `tools/xcursorgen.py`.

macOS Monterey cursor
---------------------

- Autor: Neutrovertido, hecho a partir de apple_cursor de ful1e5 (Abdulkaiz
  Khatri), <https://github.com/ful1e5/apple_cursor>.
- Dirección: <https://github.com/Neutrovertido/macOS-monterey-cursor>
- Licencia: GNU GPL 3.
- Uso: otro tema, ya construido y con cursores SVG escalables. Mostró
  dos cosas que el script tenía que resolver: un rol de cursor que es solo
  un alias de otro archivo (`progress` → `left_ptr_watch`) y la carpeta
  `cursors_scalable/`.

Breeze (KDE Plasma)
-------------------

- Autor: la comunidad KDE.
- Dirección: <https://invent.kde.org/plasma/breeze>
- Licencia: varias, sobre todo GNU GPL 2 o posterior (según el paquete de
  Fedora: BSD-3-Clause, CC0-1.0, GPL-2.0, GPL-3.0, MIT).
- Uso: sus dos temas de cursores, Breeze Dark y Breeze Light, están entre
  los temas de los que el script hace copias: las carpetas construidas
  `cursors/Breeze/Breeze` y `cursors/Breeze_Light/Breeze_Light` de la
  versión `breeze-6.8.3.tar.xz`, cuya firma (de Bhushan Shah, con su clave
  del llavero de versiones de KDE) se comprobó. Se copian tal cual y solo
  se cambian los cursores de espera y de progreso. Los archivos de los
  cursores no nombran una licencia propia; las del repositorio son las de
  arriba, y la carpeta `LICENSES/` de la versión va con ellos en
  `pointers/orig/`. Del mismo tema, instalado en el sistema, salen los
  tamaños (24, 36 y 48, dibujados a 32, 48 y 64 píxeles) y la forma de los
  cursores escalables: un SVG de 32 píxeles con `nominal_size` 24 y el
  punto activo en píxeles del SVG, listados en `metadata.json`. Solo leído.
- Antes: hasta la versión 1.3.0 se usó en su lugar un derivado, Breeze Dark
  Cursor de polirritmico (<https://github.com/polirritmico/Breeze-Dark-Cursor>,
  GNU GPL 2, y GNU LGPL 3 o posterior para los cursores). Tenía el mismo
  nombre que el Breeze Dark oficial, así que se dejó fuera.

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

Cursores animados libres
------------------------

Con estos `.ani` se probó el script. No forman parte del repositorio y
conservan sus licencias; cualquiera puede ir en `animated/`.

| Archivo en `animated/` | Original                                | Autor                      | Licencia        |
| :--------------------- | :-------------------------------------- | :------------------------- | :-------------- |
| `hourglass.ani`, `hourglass.progress.ani` | `wait.ani` y `progress.ani` de [Hackneyed](https://gitlab.com/Enthymeme/hackneyed-x11-cursors), etiqueta 0.9.3, construidos desde sus fuentes | Richard Ferreira | de tipo MIT (X11) |
| `hourglass-dark.ani`, `hourglass-dark.progress.ani` | los mismos, construidos con `DARK_THEME=1` | Richard Ferreira | de tipo MIT (X11) |
| `capitaine.ani`        | `.windows/busy.ani` de [Capitaine Cursors](https://github.com/keeferrourke/capitaine-cursors) | Keefer Rourke y otros | GNU LGPL 3 o posterior |
| `bibata.ani`           | `Busy.ani` de Bibata Modern Classic, Regular ([Bibata_Cursor](https://github.com/ful1e5/Bibata_Cursor), versión v2.0.7) | ful1e5 (Abdulkaiz Khatri) | GNU GPL 3 |
| `macos.ani`            | `Busy.ani` de macOS, Regular ([apple_cursor](https://github.com/ful1e5/apple_cursor), versión v2.0.1) | ful1e5 (Abdulkaiz Khatri) | GNU GPL 3 |
| `clock.ani`            | `Ace cursors/Counters/wait clock.ani` de [AceCursors](https://github.com/AceCentre/AceCursors) | Ace Centre | MIT |
| `material.ani`         | `cursors/MaterialLoadingDot.ani` del [tema de cursores de MaterialOS](https://github.com/materialos/Cursor-Theme) (rama `windows`) | MaterialOS | CC BY-SA 4.0 |

Los cursores de progreso que los acompañan, como `NAME.progress.ani`, son
`.windows/working-in-background.ani` de Capitaine y `Work.ani` de Bibata y
de apple_cursor.

Hackneyed no publica `.ani` hechos. Sus dos relojes de arena se
construyeron desde sus fuentes con su propio makefile
(`make wait.ani progress.ani`, y otra vez con `DARK_THEME=1`), que necesita
Inkscape, MagickWand de ImageMagick y libpng; en `INKSCAPE` se puso el
envoltorio de Inkscape de `tools/bin/`. No se copió código de Hackneyed en
este proyecto.

Los archivos de Bibata y de apple_cursor tienen cuadros PNG, los de
Bibata en catorce tamaños; por ellos el script lee cuadros PNG y varios
tamaños por cuadro. Los de apple_cursor declaran un ancho de 65 píxeles
para imágenes de 96, lo que mostró que el punto activo hay que leerlo en
píxeles de la imagen, sea cual sea el ancho declarado.
