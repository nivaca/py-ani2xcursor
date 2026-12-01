Cambios
=======

*(English: [CHANGELOG.md](CHANGELOG.md))*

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
