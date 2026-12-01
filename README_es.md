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
temas originales no se tocan. Las órdenes de uso corriente están en
[Ejemplos](#ejemplos).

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
repositorio. Se hizo con estos cuatro temas: los Breeze Dark y Breeze
Light del propio KDE, de una versión de Plasma, y otros dos desde sus
repositorios.

```
mkdir -p pointers/orig && cd pointers/orig
curl -LO https://download.kde.org/stable/plasma/6.8.3/breeze-6.8.3.tar.xz
tar -xJf breeze-6.8.3.tar.xz breeze-6.8.3/cursors breeze-6.8.3/LICENSES
rm breeze-6.8.3.tar.xz
git clone https://github.com/keeferrourke/capitaine-cursors.git
git clone https://github.com/Neutrovertido/macOS-monterey-cursor.git
cd ../..
```

KDE firma sus versiones: la firma es `breeze-6.8.3.tar.xz.sig`, junto al
archivo, y las claves están en su llavero de versiones,
<https://invent.kde.org/sysadmin/release-keyring>. Los mismos dos temas
Breeze se instalan con Plasma, en `/usr/share/icons/breeze_cursors` y
`/usr/share/icons/Breeze_Light`; copiar esas carpetas a `pointers/orig/`
también sirve.

Breeze y macOS Monterey vienen ya construidos. Capitaine Cursors trae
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
python3 ani2xcursor.py [CURSOR ...] [-x CURSOR] [--choose] [--list]
                       [--orig ORIG] [--dist DIST] [--install | --uninstall]
```

| Opción            | Qué hace                                                             |
| :---------------- | :------------------------------------------------------------------- |
| `CURSOR ...`      | los cursores que se convierten: nombres de archivos de `animated/` (`dinosaur`, `bibata`), o rutas de archivos `.ani` o de carpetas; todos los de `animated/` si no se da ninguno |
| `-x`, `--exclude` | deja fuera un cursor (se puede repetir)                              |
| `--choose`        | elige los cursores en un menú numerado                               |
| `--list`          | muestra los cursores de `animated/`, y nada más                      |
| `--animated DIR`  | la carpeta de los cursores (por omisión, `animated/`)                |
| `--orig ORIG`     | carpeta con los temas originales (por omisión, `pointers/orig`)      |
| `--dist DIST`     | carpeta de los temas nuevos (por omisión, `pointers/dist`)           |
| `--install`       | además instala los temas nuevos para Plasma                          |
| `--uninstall`     | quita los temas que instaló `--install` (solo los de los cursores nombrados, si se nombra alguno), y nada más |
| `--version`       | muestra la versión                                                   |

### Elegir los cursores

`--list` muestra lo que hay en `animated/`:

```
$ python3 ani2xcursor.py --list
bibata     54 steps, 1.8 s, 32/48/64/96 px, themes named ...-bibata
capitaine  23 steps, 0.8 s, 32 px, themes named ...-capitaine
dinosaur   6 steps, 0.8 s, 32 px, themes named ...-dinosaur
```

Luego se nombran los que se quieren, con mayúsculas o minúsculas y con o
sin `.ani`, o se dejan algunos fuera, o se eligen en un menú:

```
python3 ani2xcursor.py dinosaur bibata --install
python3 ani2xcursor.py --exclude clock --install
python3 ani2xcursor.py --choose --install
```

El menú acepta números, rangos como `2-4`, nombres o `all`. Si no se
nombra ningún cursor, se convierten todos los `.ani` de `animated/`.

Después se elige un tema en Preferencias del sistema → Apariencia →
Cursores, o con `plasma-apply-cursortheme Breeze_Dark-dinosaur`. Al abrir
un programa aparece el cursor.

### Un cursor de progreso propio

Por omisión, el mismo cursor sirve de cursor de espera y de cursor de
progreso (el de un programa que está arrancando, o que trabaja mientras se
lo puede seguir usando). Muchos juegos traen uno aparte para el progreso,
casi siempre una flecha con algo que gira al lado. Basta ponerlo junto al
otro, como `NAME.progress.ani`: los temas de `NAME` toman `NAME.ani` como
cursor de espera y `NAME.progress.ani` como cursor de progreso.

```
animated/hourglass.ani            espera: el reloj de arena solo
animated/hourglass.progress.ani   progreso: una flecha con el reloj
```

`--list` indica «own progress cursor» para estos, y un `.progress.ani`
nunca se convierte como cursor aparte.

El nombre que se añade a los temas es el del archivo `.ani`, con los
espacios cambiados por `_`: `Busy Cat.ani` da «Breeze Dark-Busy_Cat». Para
cambiarlo basta con renombrar el archivo; si dos archivos dieran el mismo
nombre, el script se niega a seguir. Un `.ani` dañado se salta con un
aviso, y los demás se hacen igual.

`--install` copia cada tema a `~/.local/share/icons` y le pone un enlace en
`~/.icons`, porque las preferencias de cursores de Plasma 6 buscan temas en
`~/.icons` y en `/usr/share/icons`, pero no en `~/.local/share/icons`.
`--uninstall` quita las dos cosas, para todos los temas que instaló el
script o, si se nombran cursores (`--uninstall clock`), solo para los temas
de esos. El script marca las carpetas que hace con un archivo
`.ani2xcursor`, y nunca reemplaza ni borra una carpeta sin esa marca.

### Instalado desde el RPM

Cada versión trae un RPM firmado para Fedora. Se importa la clave y se
instala:

```
sudo rpm --import RPM-GPG-KEY-py-ani2xcursor
sudo dnf install ./py-ani2xcursor-1.2.0-1.fc45.noarch.rpm
```

La orden es entonces `ani2xcursor`, y trabaja con las carpetas `animated/`
y `pointers/` de la carpeta actual (en una copia del código, usa las que
están junto al script). Todos los archivos de una versión van firmados,
con `SHA256SUMS`; ver [packaging/RELEASING.md](packaging/RELEASING.md).

Ejemplos
--------

Todos se corren en la carpeta del proyecto, con los cursores en
`animated/` y los temas en `pointers/orig/`. Con el RPM instalado, se
escribe `ani2xcursor` en lugar de `python3 ani2xcursor.py`.

**Ver qué cursores hay**

```
$ python3 ani2xcursor.py --list
dinosaur   6 steps, 0.8 s, 32 px, themes named ...-dinosaur
hourglass  16 steps, 0.7 s, 32/48/64 px, own progress cursor, themes named ...-hourglass
```

**Usar el reloj de arena en todos los temas, y elegir uno de ellos**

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

Al abrir un programa, mientras arranca, el puntero es una flecha con el
reloj de arena; mientras una ventana está ocupada, el reloj solo.

**Convertir todos los cursores menos dos**

```
python3 ani2xcursor.py -x clock -x material --install
```

**Elegirlos en un menú**

```
$ python3 ani2xcursor.py --choose --install
  1. bibata  (54 steps, 1.8 s, 32/48/64/96 px, own progress cursor, themes named ...-bibata)
  2. dinosaur  (6 steps, 0.8 s, 32 px, themes named ...-dinosaur)
  3. hourglass  (16 steps, 0.7 s, 32/48/64 px, own progress cursor, themes named ...-hourglass)
Cursors to convert (numbers, ranges like 2-4, names, or all): 2 3
```

**Usar un cursor de otra carpeta**

```
python3 ani2xcursor.py ~/Downloads/"Busy Cat.ani" --install
```

Los temas llevan el nombre del archivo: «Breeze Dark-Busy_Cat», etc.

**Darle a un cursor su propio cursor de progreso**

```
cp ~/Downloads/working.ani animated/dinosaur.progress.ani
python3 ani2xcursor.py dinosaur --install
```

**Probar sin instalar nada**

```
python3 ani2xcursor.py dinosaur --dist /tmp/prueba
```

Los temas nuevos solo se escriben en `/tmp/prueba/`.

**Quitar los temas de un cursor, o todos**

```
python3 ani2xcursor.py --uninstall hourglass
python3 ani2xcursor.py --uninstall
plasma-apply-cursortheme breeze_cursors
```

La última línea vuelve al cursor propio de Plasma, si el tema quitado era
el que estaba en uso.

Pruebas
-------

```
python3 tools/test.py
```

corre las pruebas, cada archivo en un proceso propio y en paralelo. Las
pruebas hacen sus propios `.ani` pequeños, y la de la firma usa una clave
desechable en una carpeta temporal.

Licencia
--------

GNU General Public License, versión 3 o posterior. Ver [LICENSE](LICENSE).
Los temas de punteros no forman parte de este repositorio y conservan sus
propias licencias; ver [docs/THIRD-PARTY_es.md](docs/THIRD-PARTY_es.md).

Nicolas Vaughan, <nicolasvaughan@proton.me>
