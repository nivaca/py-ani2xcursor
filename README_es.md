py-ani2xcursor
==============

*(English: [README.md](README.md))*

py-ani2xcursor convierte cursores animados de Windows (`.ani`) en cursores
animados para Linux, en los formatos que lee KDE Plasma, y pone cada uno en
copias de temas de punteros ya existentes. Empezó con un solo cursor, el
dinosaurio que camina de los viejos temas de Windows, pero sirve con
cualquier `.ani`.

Los cursores van en la carpeta `animated/`. Por cada `.ani` que haya allí,
y por cada tema de punteros que encuentre, el script hace una copia del
tema cuyo nombre termina con el nombre del `.ani`: con `dinosaur.ani`,
«Breeze Dark» pasa a ser «Breeze Dark-dinosaur». En esa copia, el cursor de
espera (`wait`) y el de un programa que está arrancando (`progress`) pasan
a ser el cursor animado. Los demás cursores quedan como estaban, y los
temas originales no se tocan.

El cursor se escribe dos veces:

- como archivo Xcursor, el formato clásico de X11 y Wayland, en los tres
  tamaños que usa Breeze (24, 36 y 48, con imágenes de 32, 48 y 64
  píxeles), escalado sin suavizar para que el dibujo de píxeles siga nítido;
- como cuadros SVG con su `metadata.json`, los cursores escalables de
  Plasma 6, cuando el tema los tiene (`cursors_scalable/`). En el dibujo de
  píxeles cada píxel es un cuadrado, así que el cursor se ve nítido a
  cualquier tamaño; un dibujo suave va dentro del SVG como imagen PNG.

El orden de los cuadros, el tiempo de cada uno y el punto que hace clic
(el punto activo) salen del `.ani`. Se leen los dos tipos de `.ani`: los
viejos, con mapas de bits pequeños, y los nuevos, cuyos cuadros son
imágenes PNG, a menudo en varios tamaños. Cuando un cuadro trae varios
tamaños, cada tamaño del cursor sale del más cercano; una imagen más
grande se reduce promediando, para que un dibujo suave siga suave, y una
más pequeña se agranda sin suavizar, para que el dibujo de píxeles siga
nítido.

Ningún `.ani` está en este repositorio. Los derechos de casi todos los
viejos cursores animados, el dinosaurio entre ellos, son de Microsoft, y
por tanto también los de los temas hechos con ellos; hay que poner copias
propias de los archivos en `animated/`. En
[docs/THIRD-PARTY_es.md](docs/THIRD-PARTY_es.md) hay una lista de cursores
animados libres que funcionan bien con él.

Requisitos
----------

- Python 3.14 o posterior. El script solo usa la biblioteca estándar.
- Para construir Capitaine Cursors desde sus fuentes (ver más abajo):
  Inkscape, `bc` y Pillow para `tools/xcursorgen.py`, que reemplaza a
  `xcursorgen` cuando no está instalado.

Preparación
-----------

Los temas de punteros van en `pointers/orig/`, y los temas nuevos se
escriben en `pointers/dist/`. Ninguna de las dos carpetas está en el
repositorio. Estos son los tres temas con que se hizo:

```
mkdir -p pointers/orig && cd pointers/orig
git clone https://github.com/polirritmico/Breeze-Dark-Cursor.git
git clone https://github.com/keeferrourke/capitaine-cursors.git
git clone https://github.com/Neutrovertido/macOS-monterey-cursor.git
cd ../..
```

Breeze Dark y macOS Monterey vienen ya construidos. Capitaine Cursors trae
solo las fuentes, y hay que construirlo antes (tarda unos minutos):

```
tools/build-capitaine.sh
```

Esto corre el `build.sh` del propio Capitaine, solo para su variante
oscura. Si `xcursorgen` no está instalado, `tools/xcursorgen.py` hace sus
veces. Se usa el AppImage de Inkscape de `~/AppImages/inkscape.appimage` si
existe, y si no el Inkscape del sistema.

Cualquier otro tema con un `index.theme` y una carpeta `cursors/` puede ir
también en `pointers/orig/`. Un tema que solo tiene sus fuentes se salta,
con un aviso.

Uso
---

```
python3 ani2xcursor.py [ANI ...] [--orig ORIG] [--dist DIST] [--install | --uninstall]
```

| Opción        | Qué hace                                                                 |
| :------------ | :----------------------------------------------------------------------- |
| `ANI ...`     | archivos `.ani`, o carpetas que los contienen (por omisión, `animated/`) |
| `--orig ORIG` | carpeta con los temas originales (por omisión, `pointers/orig`)          |
| `--dist DIST` | carpeta de los temas nuevos (por omisión, `pointers/dist`)               |
| `--install`   | además instala los temas nuevos para Plasma                              |
| `--uninstall` | quita los temas que instaló `--install`, y nada más                      |
| `--version`   | muestra la versión                                                       |

Lo normal es, pues:

```
python3 ani2xcursor.py --install
```

y luego elegir un tema en Preferencias del sistema → Apariencia → Cursores,
o con `plasma-apply-cursortheme Breeze_Dark-dinosaur`. Al abrir un programa
aparece el cursor.

El nombre que se añade a los temas es el del archivo `.ani`, con los
espacios cambiados por `_`: `Busy Cat.ani` da «Breeze Dark-Busy_Cat». Para
cambiarlo basta con renombrar el archivo; si dos archivos dieran el mismo
nombre, el script se niega a seguir. Un `.ani` dañado se salta con un
aviso, y los demás se hacen igual.

`--install` copia cada tema a `~/.local/share/icons` y le pone un enlace en
`~/.icons`, porque las preferencias de cursores de Plasma 6 buscan temas en
`~/.icons` y en `/usr/share/icons`, pero no en `~/.local/share/icons`.
`--uninstall` quita las dos cosas, para todos los temas que instaló el
script. El script marca las carpetas que hace con un archivo `.ani2xcursor`,
y nunca reemplaza ni borra una carpeta sin esa marca.

Pruebas
-------

```
python3 tools/test.py
```

corre las pruebas, cada archivo en un proceso propio y en paralelo. Las
pruebas hacen sus propios `.ani` pequeños.

Licencia
--------

GNU General Public License, versión 3 o posterior. Ver [LICENSE](LICENSE).
Los temas de punteros no forman parte de este repositorio y conservan sus
propias licencias; ver [docs/THIRD-PARTY_es.md](docs/THIRD-PARTY_es.md).

Nicolas Vaughan, <nicolasvaughan@proton.me>
