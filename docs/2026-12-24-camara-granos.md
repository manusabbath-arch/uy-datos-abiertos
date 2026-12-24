# Pizarra de granos de la Cámara Mercantil de Productos del País: medición (2026-12-24)

Lector: `uydatos.camara_granos`. Página: <https://camaramercantil.com.uy/cereales-y-oleaginosas/>.
El detalle de cada hallazgo está en el docstring del módulo; acá queda lo medido y cómo reproducirlo.

## La fuente

- La Cámara Mercantil de Productos del País publica en su página de cereales y oleaginosas la pizarra semanal
  (dos veces por semana, miércoles y viernes) en XLSX: `wp-content/uploads/AAAA/MM/AAAA.MM.DD_MIERCOLES.xlsx`
  (o `_VIERNES`). La página encabeza con «Al 23.12.2026» y apila los enlaces de cada año: de 2014 a 2019 son
  `.xls` (`WEB-CEREALES-2014.xls` …), de 2020 a 2024 son `.xlsx` con otro nombre (`WEB-CEREALES-2024-7.xlsx`,
  `Cereales-y-Oleaginosas-2021-1.xlsx`) y desde 2025 son los fechados.
- Fecha de corte del archivo medido: la del nombre y la última columna, 2026-12-23.
- Sin dataset en el catálogo nacional (el catálogo no se alcanzó el 2026-12-24).
- **Licencia: la Cámara no declara ninguna.** Medido el 2026-12-24: ni la página ni su pie enlazan términos,
  condiciones, aviso legal ni licencia. No se le atribuye la de otros sitios; el sello queda con `licencia=None`.

## Archivos

| recurso | bytes | filas x columnas | sha256 |
|---|---|---|---|
| `2026.12.23_MIERCOLES.xlsx` (uploads/2026/12) | 49.254 | 45 x 96 en `ESPAÑOL` | `3c66c74f33fadf9b70112fc5d776fdbc734c86562f26d98973534d67e86ee5b6` |
| `2025.12.19_VIERNES.xlsx` (uploads/2025/12, el anterior de la página) | 45.709 | 43 x 97 en `ESPAÑOL` | `3360890191ae91744d88ab3d506970345c808fd9d932d2969e99b5daa41375b9` |

XLSX (ZIP OOXML), sin codificación ni delimitador de texto. Dos hojas: `ESPAÑOL` y `ENGLISH` (se lee solo
`ESPAÑOL`). La tabla empieza en la fila 1: A1 dice «Producto por tonelada en U$S», la fila 1 rotula el día
(`Viernes`/`Miércoles`), la fila 2 trae las fechas y desde la fila 3 van los productos.

## Resultados medidos (archivo del 23/12/2026)

- 95 fechas, de 2025-12-19 a 2026-12-23, en orden y sin repetidas; **no son corridas** (saltean feriados: entre
  2025-12-19 y 2026-01-14 hay 26 días).
- 9 filas de grupo (`Trigo`, `Maíz`, `Sorgo`, `Avena`, `Alpiste…`, `Cebada`, `Girasol`, `Soja`, `Canola`) y
  **34 filas de producto**. `Alpiste` no tiene ningún producto debajo. El archivo anterior trae 32 productos.
- 34 x 95 = **3.230 celdas**, todas con algo (0 vacías): 587 son un número, 642 un rango en texto `a/b`,
  1.561 dicen «Nominal» y 440 son asteriscos (270 con `*****` y 170 con `******`, el número no significa otra
  cosa). El archivo del 19/12/2025 sí trae 6 celdas vacías.
- Posición, sacada del texto del producto: 16 productos «Montevideo», 8 «Nueva Palmira», 1 «Establecimiento»
  (pellets de afrechillo) y 9 que no la nombran (`posicion = None`).
- La misma descripción («Exportación: Puesta en Nueva Palmira o su equivalente a levantar - Compradores - ZAFRA
  NUEVA 2026/2027») aparece bajo Soja y bajo Canola: 33 textos distintos para 34 filas; la clave es
  `(rubro, producto)`.
- Precios: 170 a 575 US$/t, **salvo un 180190 en U6** (trigo exportación granel, Nueva Palmira, 2026-03-18),
  que se informa tal cual y no se corrige. Rangos: 160 a 550.
- La hoja `ENGLISH` difiere en dos celdas (BW12 y BX12 del maíz) y trae un «Viernes» en CA1; no se lee.
- El día de la semana publicado miente tres veces: 2026-02-17 (martes) y 2026-09-15 (martes) dicen «Miércoles»;
  2026-07-16 (jueves) dice «Viernes». La fecha es la de la fila 2. El archivo anterior trae un «Miércoles » con
  espacio al final: la etiqueta se normaliza.

## Trampas y contrato

- La URL cambia dos veces por semana: `url_vigente()` la saca de la página y elige el `.xlsx` fechado más
  reciente por la fecha del nombre (hoy `2026.12.23_MIERCOLES.xlsx`); rechaza 0 enlaces, fechas imposibles
  (`2026.13.40`) y dos enlaces con la misma fecha. Si la página no responde, queda la última URL medida.
- `leer()` devuelve 8 columnas: `rubro`, `producto`, `posicion`, `fecha`, `estado`, `precio_usd_t`,
  `minimo_usd_t`, `maximo_usd_t`. `estado` es `precio`, `rango`, `nominal`, `sin_precio` o `vacio`; un estado
  sin precio deja los tres números en `None`, nunca 0.
- Rechaza (`CamaraInvalido`) hoja `ESPAÑOL` ausente, A1 distinta, columna sin etiqueta de día, fecha que no es
  fecha o repetida o fuera de orden, precio `<= 0`/infinito/`NaN`/booleano, texto desconocido, rango invertido,
  «180,5» (no se midió ningún decimal), producto sin nombre, antes de su grupo o repetido, y producto que nombra
  dos posiciones.

## Verificación

- 46 tests sin red y 2 `red` contra el archivo real.
- `python -m uydatos.verificar camara_granos`: 3.230 filas, 8 columnas, 49.254 bytes, sha256 `3c66c74f33fa…`;
  la fila quedó en `docs/fuentes.json`.
