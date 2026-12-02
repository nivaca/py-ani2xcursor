# py-ani2xcursor 1.3.1: descripción

## Análisis

py-ani2xcursor convierte cursores animados de Windows (`.ani`) en cursores
animados para KDE Plasma en Linux y pone cada uno, como cursor de espera y
de progreso, en copias de temas de punteros ya existentes, que llevan al
final del nombre el del cursor. Nicolas Vaughan lo hizo el 1 de diciembre
de 2026 para un cursor concreto, el dinosaurio que camina de los viejos
temas de Windows; por eso se llamó primero py-ani2xcursor-dino. En la
versión 1.1.0 pasó a aceptar cualquier número de cursores, en la 1.2.0, la
primera publicada como versión, a dejar elegir cuáles se convierten, y en
la 1.3.0 a dar a cada uno su propio cursor de progreso. La 1.3.1 usa
los temas Breeze del propio KDE y se publica solo en GitHub.

Los requisitos salieron de ahí. El cursor tenía que verse en Plasma 6 tal
como era, con sus seis cuadros, sus tiempos y su punto activo, sin que el
escalado lo emborronara. Los temas originales no debían tocarse: cada uno
recibe una copia nueva, que se elige aparte en las preferencias. Bastaba
con dos roles, el de espera (`wait`) y el de un programa que arranca
(`progress`), con todos sus alias. Y el script tenía que poder repetirse
sin riesgo, instalar los temas para el usuario y quitarlos después.

## Diseño

El programa es un script, `ani2xcursor.py`, con tres partes. La primera
elige y lee los `.ani`: los de la carpeta `animated/` que se nombren (o
todos, menos los excluidos, o los elegidos en un menú numerado), o los
archivos y carpetas que se le den. Cada uno es un archivo RIFF con una
cabecera (`anih`), listas opcionales de tiempos (`rate`) y de orden (`seq
`), y los cuadros, cada uno un `.cur` completo. Sus imágenes, mapas de
bits (1, 4, 8, 24 o 32 bits, con paleta y máscara AND) o PNG, se
decodifican a mano, y un cuadro conserva todos los tamaños que traiga. El
resultado es una lista de pasos, cada uno con su cuadro en ARGB y su
retardo en milisegundos.

La segunda escribe el cursor en dos formatos. El Xcursor, el formato
clásico, lleva cada cuadro en tres tamaños nominales, 24, 36 y 48, con
imágenes de 32, 48 y 64 píxeles, como en Breeze. Los cursores escalables
de Plasma 6 (`cursors_scalable/`) son un SVG por cuadro y un
`metadata.json` con el punto activo y el retardo.

La tercera arma los temas. Busca en `pointers/orig/` las carpetas con
`index.theme` y `cursors/` y, por cada cursor, copia cada una a
`pointers/dist/` con el nombre del tema más un sufijo, cambia los dos
roles y rehace sus alias. El sufijo es el nombre del archivo `.ani`, con
los espacios cambiados por `_`: `dinosaur.ani` da «Breeze Dark-dinosaur». Un
archivo `.ani2xcursor` marca las carpetas hechas por el script, que nunca
reemplaza ni borra una carpeta sin esa marca.

Hay además herramientas en `tools/`: `build-capitaine.sh` construye el tema
Capitaine Cursors desde sus fuentes, `xcursorgen.py` reemplaza a
`xcursorgen` cuando no está instalado y `test.py` corre las pruebas.

## Implementación

El script está escrito en Python 3.14 y solo usa la biblioteca estándar;
`tools/xcursorgen.py` usa Pillow para leer los PNG. El proyecto tiene 12
archivos de código y unas 2200 líneas.

### Cursor de progreso propio

Si junto a `NAME.ani` hay un `NAME.progress.ani`, los temas de `NAME` lo
usan como cursor de progreso (una flecha con el signo de espera) y
`NAME.ani` como cursor de espera; si no, el mismo sirve para los dos. Ese
archivo nunca se convierte solo, y si no se puede leer se usa el de espera
para los dos, con error al final.

### Elección de los cursores

Un nombre se busca primero entre los `.ani` de `animated/`, sin importar
mayúsculas ni la extensión, y solo después como ruta. `--list` muestra
cada cursor con sus cuadros, su duración, sus tamaños y el sufijo de sus
temas. `--choose` necesita una terminal, y sin ella termina con un aviso.
La marca de cada tema guarda su cursor, y así `--uninstall NOMBRE` quita
solo los temas de ese cursor.

### Cuadros PNG y varios tamaños

Los `.ani` nuevos guardan cada cuadro como PNG, a veces en muchos tamaños
(Bibata trae catorce, de 16 a 96 píxeles). El script los decodifica con
`zlib` y los cinco filtros del formato. Cada tamaño del cursor sale de la
imagen más cercana: si es más grande se reduce promediando, con el color
ponderado por el alfa, y si es más pequeña se agranda por vecino más
cercano. Un cuadro suave (alfa parcial o demasiados tramos) va dentro del
SVG como PNG incrustado, y el tamaño nominal de un cuadro SVG es tres
cuartos de su ancho. El punto activo se lee siempre en píxeles de la
imagen, aunque el ancho declarado sea otro (apple_cursor declara 65 para
imágenes de 96).

### Varios cursores

Un `.ani` dañado no detiene a los demás: se salta con un aviso, y el
script termina con error solo después de hacer el resto. Si dos archivos
dan el mismo sufijo (`Busy Cat.ani` y `Busy_Cat.ani`), se escribirían uno
encima del otro, así que el script se niega antes de hacer nada. El
Xcursor de cada cursor se escribe en una carpeta temporal y se copia a
cada tema.

### Escalado y píxeles invertidos

El dinosaurio es un dibujo de píxeles de 32 por 32. Se escala por vecino
más cercano, de modo que cada píxel se vuelve un bloque. Los píxeles que
Windows invierte (máscara activa y color distinto del negro) no tienen
equivalente en ARGB y se dibujan negros; el dinosaurio no tiene ninguno.

### Cursores SVG

Cada cuadro se escribe como un SVG de rectángulos, uno por cada tramo de
píxeles iguales en una fila, con `shape-rendering="crispEdges"`. Sigue la
convención del Breeze instalado: un SVG de 32 píxeles con `nominal_size`
24 y el punto activo en píxeles del SVG.

### Alias que son archivos

En macOS Monterey, `progress` es un enlace a `left_ptr_watch`, que es un
archivo propio al que apuntan otros nombres. Por eso cada rol y cada alias
se rehace: el rol como archivo y los alias como enlaces a él.

### Construcción de Capitaine

El `build.sh` de Capitaine pide a `inkscape -V` su versión para elegir la
opción de exportar. El AppImage de Inkscape imprime antes una línea de
consejo, y `build.sh` no la entiende. `tools/bin/inkscape` la quita, y
`build-capitaine.sh` pone siempre `tools/bin` al comienzo del `PATH`.
Solo se construye la variante oscura, y al final se comprueba que haya
cursores.

### Instalación

`--install` copia cada tema a `~/.local/share/icons` y le pone un enlace
en `~/.icons`, porque las preferencias de cursores de Plasma 6.8 buscan en
`~/.icons` y en `/usr/share/icons`, pero no en `~/.local/share/icons`.
`--uninstall` quita el enlace y la carpeta, y avisa si el tema quitado era
el activo.

## Validación

Hay 26 pruebas en tres archivos, que `tools/test.py` corre en paralelo,
cada archivo en un proceso propio. No usan el dinosaurio: hacen sus
propios `.ani` de 4 bits. Comprueban la lectura del `.ani` (cuadros, punto
activo, tiempos, `seq ` y `rate`, paleta, máscara, píxeles invertidos y un
archivo que no es `.ani`), los cuadros PNG con cada filtro y con paleta,
los cuadros de varios tamaños y la elección entre ellos, la reducción por
promedio, el Xcursor en cada tamaño, el alfa premultiplicado, los cuadros
SVG y su `metadata.json`, y el sustituto de `xcursorgen`. Sobre temas
pequeños hechos en la prueba revisan las copias y sus nombres con
traducciones, los roles y alias, un rol que era un enlace, los cursores
escalables, un tema con solo fuentes, la repetición, una carpeta ajena que
no debe borrarse, una carpeta con varios `.ani` (uno dañado y dos con el
mismo sufijo), y la instalación y desinstalación en una carpeta personal
hecha para la prueba, de todo o por cursor, y un cursor con su propio
cursor de progreso (usado solo en ese rol, nunca convertido solo, y
reemplazado por el de espera si está dañado) y dos juegos con el mismo
nombre, rechazados antes de escribir nada. Otras prueban la elección de
cursores (nombres, exclusiones, repetidos, desconocidos, las respuestas
del menú, `--list` y `--choose` sin terminal) y el empaquetado: la misma
versión en el script, el spec, los registros de cambios y esta
descripción, y la firma de una versión con una clave desechable en un
`GNUPGHOME` temporal.

Aparte de las pruebas, los cuadros se dibujaron y revisaron a ojo,
`libXcursor` cargó cada cursor en cada tamaño, Inkscape dibujó los cuadros
SVG, y los tres temas se instalaron y se eligieron en Plasma 6.8. Seis
cursores (el dinosaurio y cinco libres: Capitaine, Bibata, apple_cursor,
AceCursors y MaterialOS) se dibujaron cuadro por cuadro con su punto
activo, y `libXcursor` cargó en cada tamaño los dieciocho temas hechos con
ellos. Lo mismo se hizo con los cursores de progreso y con los dos relojes
de arena de Hackneyed, construidos desde sus fuentes.

## Plataforma

Funciona en Linux con KDE Plasma 6; se probó en Fedora 45 con Plasma 6.8.
Los archivos Xcursor sirven también en otros escritorios de X11 y Wayland.
Necesita Python 3.14 o posterior. Para construir Capitaine hacen falta
además Inkscape, `bc` y Pillow. No necesita internet, salvo para clonar los
temas.

## Ambiente

Fue desarrollado en Fedora 45, con Python 3.15, Inkscape 1.4.4 (AppImage) y
KDE Plasma 6.8. El código y las versiones están en GitHub
(<https://github.com/nivaca/py-ani2xcursor>). Cada versión trae un RPM
firmado para Fedora (`sudo rpm --import RPM-GPG-KEY-py-ani2xcursor`, luego
`sudo dnf install` del RPM), que instala la orden `ani2xcursor`; trabaja
con las carpetas `animated/` y `pointers/` de la carpeta actual. También se
puede clonar el repositorio, clonar los temas en `pointers/orig/`, poner
los `.ani` en `animated/` y correr `python3 ani2xcursor.py --install`.
Todos los archivos de una versión van firmados, con `SHA256SUMS`. Los
temas instalados quedan en `~/.local/share/icons`, con un enlace en
`~/.icons`; el tema activo se elige en Preferencias del sistema →
Apariencia → Cursores. Los `.ani` no están en el repositorio, porque los
derechos de casi todos, el dinosaurio entre ellos, son de Microsoft.

Los README traen una sección de ejemplos con las órdenes de uso corriente
y lo que imprimen.

### Los temas Breeze de KDE

Los temas Breeze Dark y Breeze Light son los oficiales, tomados de la
versión firmada `breeze-6.8.3.tar.xz` de Plasma (firma comprobada con la
clave del llavero de versiones de KDE). Antes se usaba un derivado,
Breeze Dark Cursor, que tenía el mismo nombre que el oficial. Dos juegos
con un mismo nombre escribirían las mismas carpetas, así que el script
compara todos los nombres antes de escribir nada y, si dos coinciden, se
detiene nombrando los dos.

Contacto: nicolasvaughan@proton.me
