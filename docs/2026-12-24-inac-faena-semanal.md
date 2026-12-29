# Faena semanal de INAC: medición del 24/12/2026

Lector nuevo: `uydatos.inac_faena_semanal`. La planilla trae la faena semanal de bovinos y ovinos en
establecimientos habilitados a nivel nacional, en número de cabezas, desde 2005.

## La fuente

| Qué | URL | Medido el 24/12/2026 |
|---|---|---|
| Página «Faena» de INAC | `https://www.inac.uy/innovaportal/v/5539/37/innova.bs/faena` | HTTP 200, 58.023 bytes de HTML; enlaza exactamente una vez a `evolucion-semanal-de-faena.xlsx`. También enlaza otras series (ver candidatas). |
| Planilla de faena semanal | `https://www.inac.uy/innovaportal/file/11998/1/evolucion-semanal-de-faena.xlsx` | HTTP 200, 300.663 bytes, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`. |
| Términos y condiciones del portal de INAC | `https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac` | HTTP 200, 67.483 bytes; título «Términos y Condiciones de Uso del Portal del Instituto Nacional de Carnes (INAC)». |

- La planilla se publica en el sitio de INAC, no en el catálogo nacional de datos abiertos: no hay
  dataset CKAN ni recurso con identificador.
- **Se reescribe todas las semanas en la misma URL.** La dirección no cambia; el archivo sí. Por eso
  la línea de base guarda la forma (1146 filas, 4 columnas) y el test de red fija la forma y la fecha
  mínima, nunca el sha256. El 24/12/2026 el sha256 medido fue
  `d936d2a37646b0accb7416117c18660f37f0143b6c4ec369d7a69f4c6b0d2fdd`.
- **Términos de INAC**: el lector trabaja sobre una copia local. El paquete no publica una URL pública
  de datos ni redistribuye el archivo; cada usuario lo baja del portal de INAC bajo sus términos.

## El archivo

- XLSX de verdad (firma `PK\x03\x04`), 300.663 bytes.
- **Dos hojas**: `Bovinos` (1384 filas x 26 columnas) y `Ovinos` (1382 filas x 26 columnas). No hay
  hoja de porcinos. Las columnas 9 a 26 están vacías en todas las filas: solo las 8 primeras llevan
  datos.
- Cabecera: fila 3 `FAENA SEMANAL DE BOVINOS` / `FAENA SEMANAL DE OVINOS`; fila 4 `EN ESTABLECIMIENTOS
  HABILITADOS A NIVEL NACIONAL`; fila 5 `En número de cabezas`; fila 7 `Desde el 02/01/2005`; fila 8
  con las categorías. Los datos empiezan en la fila 9 y terminan en la fila 1154; las filas 1155 a
  1384 están vacías.
- Las dos primeras columnas de la fila 8 no tienen encabezado: son la fecha de inicio (domingo) y la
  de cierre (sábado) de cada semana.
- Columnas de `Bovinos`: `Novillos`, `Vacas`, `Vaquillonas`, `Terneros`, `Toros`, `Total`.
- Columnas de `Ovinos`: `Borregos`, `Capones`, `Carneros`, `Corderos`, `Ovejas`, `Total`.
- **1146 semanas en cada hoja**, con idénticas fechas de inicio y cierre, de la que cierra el
  **08/01/2005** a la que cierra el **19/12/2026**. La suma de las cinco categorías coincide con el
  total en todas las semanas de `Ovinos` y en 1142 de 1146 de `Bovinos`.

### La semana al 19/12/2026

| Especie | Cabezas por categoría | Total |
|---|---|---|
| Bovinos | Novillos 23.983 · Vacas 18.814 · Vaquillonas 6.635 · Terneros 73 · Toros 808 | **50.313** |
| Ovinos | Borregos 386 · Capones 1.521 · Carneros 190 · Corderos 22.847 · Ovejas 3.277 | **28.221** |

La primera semana (02/01/2005 a 08/01/2005) trae 48.636 bovinos y 14.659 ovinos.

Rangos medidos por columna (cabezas por semana):

| Hoja | Columna | Mínimo | Máximo |
|---|---|---:|---:|
| Bovinos | Novillos | 4.725 | 36.084 |
| Bovinos | Vacas | 4.920 | 27.946 |
| Bovinos | Vaquillonas | 1.743 | 9.472 |
| Bovinos | Terneros | 23 | 1.607 |
| Bovinos | Toros | 144 | 1.366 |
| Bovinos | Total | 12.264 | 67.534 |
| Ovinos | Borregos | 2 | 9.612 |
| Ovinos | Capones | 2 | 11.648 |
| Ovinos | Carneros | 0 | 777 |
| Ovinos | Corderos | 68 | 69.454 |
| Ovinos | Ovejas | 7 | 27.468 |
| Ovinos | Total | 119 | 86.170 |

## Las trampas

1. **Cinco filas con fechas incoherentes, conservadas tal cual.** En 5 de las 1146 filas
   `fin - inicio` no son 6 días:
   - 2015-12-27 a **2015-01-02** (-359 días): el año del cierre está mal y sería 2016.
   - 2021-02-07 a 2021-03-13 (34 días) y 2021-02-14 a 2021-03-20 (34 días): repiten fechas de inicio
     de febrero en marzo.
   - 2021-03-21 a 2021-03-28 (7 días) y 2021-03-29 a 2021-04-03 (5 días).

   Consecuencias: la fecha de inicio se repite dos veces (07/02/2021 y 14/02/2021), la serie de
   cierres tiene 4 saltos y el cierre del 02/01/2015 queda fuera de orden. La fecha de **cierre** es
   única en las 1146 filas, así que el lector usa el cierre como clave `semana`, expone `inicio` sin
   corregirlo y devuelve las filas en el orden de la hoja: no reordena ni repara.
2. **Cuatro celdas con media cabeza.** En `Bovinos`, las semanas al 24/01/2026 y 31/01/2026 traen
   `Vacas` = 18137,5 y 18146,5, y `Total` = 46081,5 y 49447,5. Una cantidad de cabezas no es entera,
   pero rechazar el archivo entero dejaría afuera toda la serie: los valores se devuelven sin redondear
   y la columna no exige entero a propósito.
3. **Cuatro totales de `Bovinos` que no suman sus categorías.** 26/02/2023 a 04/03/2023: 45.173 contra
   45.174 (-1); 05/03/2023 a 11/03/2023: 47.347 contra 47.348 (-1); 19/03/2023 a 25/03/2023: **44.595
   contra 44.525 (+70)**; 12/11/2023 a 18/11/2023: 56.834 contra 56.835 (-1). No se recalcula ni se
   exige la identidad; el total se devuelve como lo publica INAC.
4. **32 celdas vacías en `Ovinos`, y 3 ceros que no son vacíos.** 26 vacíos en `Carneros`, 5 en
   `Borregos` y 1 en `Corderos`, todos en filas con fechas y total. La semana al 11/04/2020 trae
   `Borregos` y `Carneros` vacíos y total 119; la del 02/05/2020 trae además `Corderos` vacío y total
   520. Los vacíos salen `None`, nunca 0. En cambio `Carneros` tiene tres ceros reales (semanas al
   03/01/2009, 06/07/2019 y 27/07/2019), que se devuelven como 0. En `Bovinos` no hay vacíos ni ceros.
5. **26 columnas declaradas, 8 con datos.** Cualquier valor en las columnas 9 a 26 rechaza el archivo
   en lugar de ignorarse: sería una categoría nueva. También rechaza una hoja de más (por ejemplo
   `Porcinos`), una hoja de menos, un título o una categoría renombrada; la cabecera se verifica por
   posición y texto exacto.
6. **Las hojas tienen que estar alineadas.** Si una hoja cambia una fecha o pierde una semana, la
   lectura rechaza en lugar de emparejar semanas distintas.

## Candidatas de la misma página (no entran en este lote)

La página «Faena» enlaza además estas series; solo se midió que los enlaces están en el HTML (HTTP
200 de la página), **sin medir los archivos**:

| Enlace | Qué promete el nombre |
|---|---|
| `.../file/1277/1/serie-anual-faena-bovinos-edad-y-departamento-origen-ganado-desde-1991_c1277.xls` | Faena anual de bovinos por edad y departamento de origen desde 1991 |
| `.../file/1278/1/serie-anual-faena-ovinos-categoria-y-departamento-origen-ganado-desde-1991_c1278.xls` | Faena anual de ovinos por categoría y departamento desde 1991 |
| `.../file/1279/1/serie-anual-faena-porcinos-categoria-y-departamento-origen-ganado-desde-1991_c1279.xls` | Faena anual de porcinos por categoría y departamento desde 1991 |
| `.../file/1254/1/serie-mensual-peso-promedio-haciendas-bovinas-por-categoria-desde-1995_c1254.xls` | Peso promedio mensual de haciendas bovinas por categoría desde 1995 |
| `.../file/1273/1/serie-mensual-peso-promedio-haciendas-ovinas-por-categoria-desde-1995_c1273.xls` | Peso promedio mensual de haciendas ovinas por categoría desde 1995 |
| `.../file/4468/1/serie-mensual-faena-bovinos-por-establecimiento-y-categoria-desde-2005_c4468.xls` | Faena mensual de bovinos por establecimiento y categoría desde 2005 |
| `.../file/13350/1/serie-mensual-faena-equinos-por-establecimiento-desde-2005_c13350.xls` | Faena mensual de equinos por establecimiento desde 2005 |

La página también enlaza `serie-semanal-de-dressing.xlsx` (otro lector) y series mensuales de ovinos,
porcinos, aves y pesos (`c5398`, `c7714`, `c20159`, `c21972`, `c1274`). Ninguna se incluyó en este
lote.

## Revisiones de INAC

Medido el 29/12/2026 (1147 semanas, 300.697 bytes) contra la copia del 24/12. En las 1146 semanas comunes cambiaron
solo los ovinos de tres:

| semana al | categorías | total |
|---|---|---|
| 05/12/2026 | capones 1.027 → 1.117 · corderos 17.122 → 17.028 | 26.190 → 26.186 |
| 12/12/2026 | corderos 17.636 → 18.005 | 24.905 → 25.274 |
| 19/12/2026 | capones 1.521 → 1.510 · carneros 190 → 238 · corderos 22.847 → 22.687 · ovejas 3.277 → 3.248 | 28.221 → 28.069 |

Hasta el 28/12 el test `red` fijaba la semana al 19/12/2026, que es de las que INAC todavía corrige.

## Verificación

- 38 tests sin red y 1 test `red` contra la fuente real.
- Suite completa del 24/12/2026: 2608 passed, 87 deselected (el deselected incluye el test `red` nuevo).
- Fixture real: `tests/fixtures/inac_faena_semanal.xlsx` (300.663 bytes, sha256
  `d936d2a37646b0accb7416117c18660f37f0143b6c4ec369d7a69f4c6b0d2fdd`).
- Línea de base del 24/12/2026: 1146 filas, 4 columnas (`semana`, `inicio`, `bovinos`, `ovinos`),
  300.663 bytes.
- El test `red` fija la forma, la semana al 20/12/2025 (45.500 bovinos, 40.976 ovinos) y el mínimo de
  1146 semanas; no fija el sha256 porque el archivo se reescribe cada semana en la misma URL.
