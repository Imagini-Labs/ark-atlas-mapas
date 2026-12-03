# ARK Atlas — mapas sin Internet

Mapas para la app **ARK Atlas**, un archivo por provincia o estado, en formato [mapsforge](https://github.com/mapsforge/mapsforge) (`.map`).

- **Datos:** © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), disponibles bajo la [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Extractos de [Geofabrik](https://download.geofabrik.de/).
- **Descargas:** en [Releases](../../releases), una versión por país (`mapas-ar`, …).
- **Catálogo para la app:** [`catalogo.json`](catalogo.json): cada región con su nombre, país, enlace, tamaño, fecha y un contorno simplificado (para saber en qué provincia está "mi lugar").
- **Cómo se generan:** [`.github/workflows/generar.yml`](.github/workflows/generar.yml) baja el país de Geofabrik, toma los límites administrativos de OpenStreetMap (`admin_level` de `paises.json`), recorta cada región con unos 5 km de margen (`osmium extract`) y la convierte con `mapsforge-map-writer`. Corre una vez por mes y a mano desde Actions → "Generar mapas".
- **Agregar un país:** sumar una línea a [`paises.json`](paises.json) con su ruta de Geofabrik y el `admin_level` de sus provincias/estados (en la mayoría de los países es 4).

The map data is © OpenStreetMap contributors and is available under the Open Database License (ODbL). These map files are a Produced Work derived from that database.
