# Calidad de agua en arroyos de Montevideo: medición (2026-12-18)

Lector: `uydatos.arroyos_montevideo`. Dataset `intendencia-montevideo-monitoreo-de-calidad-en-los-cuerpos-de-agua`.
El detalle de cada hallazgo está en el docstring del módulo; acá queda lo medido.

## Archivo

Un solo recurso, «Monitoreo de calidad de cuerpos de agua» (CSV), 100.054 bytes, sha256
`771b92ddacc06d590d3cc165440755934ef420d7b46e57f5e1ce6e9b6afdeb9c`. ASCII, coma, LF, sin BOM, 19 columnas.
Orden descendente por fecha.

## Lo que el issue no sabía

- **32 estaciones, no 65.** La ficha dice 65 puntos; el CSV trae 32 (20 o 21 activas por año desde 2015).
- **El ISCA viene calculado**, pero falta en 380 de 1.146 filas: todo 2012 a 2014 (326 filas) y 12 estaciones
  completas (`M4` incluida, que sigue activa). 317 de esas filas tienen los insumos que nombra la ficha; el lector
  no calcula el ISCA porque no hay fórmula publicada.
- **No hay unidades ni diccionario**: el lector no las inventa.
- **`nombre_arroyo` es el curso principal de la cuenca**: solo 4 valores para 32 estaciones; `Carrasco` agrupa
  cañadas y los arroyos Manga y Toledo.
- **Pisos sin marca**: `sst` = 25 en 903 de 1.092 valores y ninguno menor; `cromo` y `plomo` con mínimo 0,005.
- **Último dato: 2026-07-29**, casi cinco meses antes de la modificación de la ficha (2026-12-17).
- Vacíos: `ph`/`ce`/`od`/`amonio` juntos en 43 filas; `temperatura` en 22 y `coliformes_fecales` en otras 22;
  `nh3` vale 0 en 31 filas (cero publicado).
- Conjunto de estaciones: 29 (2012), 32 (2014), 21 desde 2015. Un promedio anual mezcla puntos distintos.

## Verificación

- 47 tests sin red y 1 `red` contra el catálogo real.
- Mutaciones: 24 de 24 muertas (4 sobrevivieron al principio y se agregaron tests).
