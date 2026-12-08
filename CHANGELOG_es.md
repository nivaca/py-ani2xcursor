Cambios
=======

*(English: [CHANGELOG.md](CHANGELOG.md))*

## Sin publicar

- El guion de publicación (`tools/release.py`) pone la etiqueta con
  nicolasvaughan@proton.me, la dirección de la clave de firma, como la de
  quien etiqueta, para que GitHub la muestre como verificada; los commits
  conservan la suya.

## 1.3.1 (2026-12-01)

- Los Breeze Dark y Breeze Light del propio KDE, de la versión firmada de
  Plasma, reemplazan al Breeze Dark Cursor de polirritmico entre los temas
  usados; el README explica cómo obtenerlos.
- Dos juegos de punteros con el mismo nombre se rechazan antes de escribir
  nada, y el aviso dice cuáles son. Antes, el segundo ya había reemplazado
  la copia del primero cuando el script se detenía.
- Las versiones se publican solo en GitHub; el repositorio de Codeberg ya
  no se mantiene al día.

## 1.3.0 (2026-12-01)

- Un cursor animado puede tener su propio cursor de progreso: si en
  `animated/` hay un `NAME.progress.ani` junto a `NAME.ani`, los temas de
  `NAME` lo toman como cursor de progreso (una flecha con algo que gira), y
  `NAME.ani` sigue siendo el de espera. Sin él, `NAME.ani` sirve para los
  dos, como antes. `--list` dice qué cursores tienen uno, y ese archivo
  nunca se convierte como cursor aparte. Si no se puede leer, se usa el de
  espera para los dos, y el script termina con error.
- Los cursores libres que se sabe que funcionan, en
  `docs/THIRD-PARTY_es.md`, incluyen ahora el reloj de arena de Hackneyed
  (construido desde sus fuentes) y los cursores de progreso de Bibata,
  apple_cursor y Capitaine.
- Los README tienen una sección de ejemplos: ver los cursores, usar uno o
  varios, dejar algunos fuera, el menú, un cursor de otra carpeta, un
  cursor de progreso propio, probar sin instalar y desinstalar.
- Al hacer una versión, se activan antes las versiones (releases) del
  repositorio de Codeberg, que vienen desactivadas en uno creado por la API.

## 1.2.0 (2026-12-01)

La primera versión publicada, firmada y con RPM.

- Elegir los cursores que se convierten: por nombre
  (`ani2xcursor dinosaur bibata`), dejando algunos fuera (`--exclude`) o en
  un menú numerado (`--choose`). `--list` muestra los cursores de
  `animated/`, con sus cuadros, su duración, sus tamaños y el nombre que
  reciben sus temas.
- `--uninstall` acepta también nombres, y entonces quita solo los temas de
  esos cursores.
- Cada `.ani` de `animated/` da su propia copia de cada tema de punteros,
  con el nombre del archivo (`dinosaur.ani` da «Breeze Dark-dinosaur»).
- Se leen los `.ani` nuevos: cuadros PNG, en uno o varios tamaños. Cada
  tamaño del cursor sale de la imagen más cercana; las más grandes se
  reducen promediando, y los cuadros suaves van en los cursores SVG como
  PNG incrustado.
- Un `.ani` dañado se salta, y dos archivos que darían el mismo nombre se
  rechazan.
- Instalado desde el RPM, la orden `ani2xcursor` trabaja con las carpetas
  `animated/` y `pointers/` de la carpeta actual.
- El proyecto se llama ahora py-ani2xcursor (antes py-ani2xcursor-dino).

## 1.0.0 (2026-12-01)

Primera versión, publicada sin release: `dinosaur.ani` como cursor de
espera y de progreso de una copia «-dino» de cada tema de punteros, como
Xcursor y como cursores SVG de Plasma 6, con `--install` y `--uninstall`.
