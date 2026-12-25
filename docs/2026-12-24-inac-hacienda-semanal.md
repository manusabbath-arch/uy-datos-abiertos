# Precios semanales de hacienda de INAC: medición (2026-12-24)

Lector: `uydatos.inac_hacienda_semanal`. Página: <https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios>.
Es el hermano semanal de `inac_hacienda` (misma página, archivo mensual `.../10953/...`). El detalle de cada
hallazgo está en el docstring del módulo; acá queda lo medido y cómo reproducirlo.

## La fuente

- INAC publica en su página de precios el XLSX
  `https://www.inac.uy/innovaportal/file/10952/1/webinac---serie-semanal-precios-de-hacienda.xlsx`
  (HTTP 200, **1.151.501 bytes**, sha256 `f355b2f1387ba0dba3283fdd1a095b0cef63a05afd73197eebbc82854006dfaf`).
  Se reescribe cada semana en la misma URL; la última semana medida es la que empieza el **2026-12-13**.
- Sin dataset en el catálogo nacional (lectura directa de la página).
- **Licencia: INAC no declara una licencia abierta.** Sus términos y condiciones de uso están en
  <https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac>;
  el sello queda con `licencia = None`, esa URL en `licencia_url`, y el lector es local (no publica una URL
  propia ni redistribuye los datos).

## Archivos

| hoja | filas x columnas declaradas | filas de datos | layout (cabeceras / primera fila) |
|---|---|---|---|
| `NOVILLO` | 1.420 x 21 | 1.403 con fecha (+1 fila en texto, +1 vacía) | filas 10–13 / 14 |
| `VACA` | 1.419 x 21 | 1.404 | filas 10–13 / 14 |
| `VAQUILLONA` | 1.419 x **16.384** | 1.404 | filas 10–13 / 14 |
| `CORDERO` | 911 x **16.383** | 900 | filas 8–10 / 11 |
| `OVEJA` | 691 x **16.384** | 677 | filas 8–10 / 11 |

XLSX (ZIP OOXML), sin codificación ni delimitador de texto; 7 hojas: las 5 de datos y `Gráfico Bovinos` y
`Gráfico Ovinos`. El esquema **no coincide con el mensual**: el mensual tiene una sola hoja `HACIENDA` con una
fila por producto y 13 columnas de precio; el semanal tiene una hoja por producto con tres layouts.

**Tiempo y memoria de lectura:** acotando cada hoja a sus columnas útiles (21, 17, 21, 12 y 8), `leer()` tarda
**2,35 s** (2,97 s la primera lectura) sobre el archivo de 1,15 MB. `hojas.leer` sin tope sobre `VAQUILLONA`
(16.384 columnas declaradas) murió por falta de memoria en la medición.

**Celdas sueltas fuera de la tabla (se ignoran):** `#DIV/0!` en `VAQUILLONA` columnas 22–25 (filas 1274–1275),
valores sueltos en `VACA` columnas 18–21 (fila 2023-06-11), y fechas y números en `OVEJA` columnas 9–18 y 21–25
(filas 605–606).

## Resultados medidos (archivo del 24/12/2026)

- **5.788 filas de datos**: 1.403 de novillo, 1.404 de vaca, 1.404 de vaquillona, 900 de cordero y 677 de oveja.
  `sin_fecha = 1`: la fila 1111 de `NOVILLO` trae `Sem_Inicio = "31/02/2021"` (texto, fecha imposible) con
  precio 1,783 y `Sem_Fin = 2021-02-06`; `VACA` y `VAQUILLONA` traen esa semana como 2021-01-31 (en pie 1,494 y
  1,767). No se corrige ni se deduce: se saltea y se cuenta.
- **Las series empiezan en años distintos:** bovinos el 2000-01-02 (`NOVILLO` 1.403 semanas por la fila
  salteada; `VACA` y `VAQUILLONA` 1.404), `CORDERO` el 2009-09-20 (900), `OVEJA` el 2013-12-29 (677) pero sin
  precio hasta el 2017-01-01: **160 filas iniciales con `None`**. `CORDERO` tiene 4 semanas con fecha y sin
  precio: 2016-05-22, 2020-04-05, 2020-04-26 y 2026-07-26. Un vacío es `None`, nunca 0.
- **Columnas de precios (USD/kg):** bovinos contado «en pie», «en predressing» y «en 4ta balanza»; corrientes a
  45 días «puesto en frigorífico», «a levantar», «a campo» (desde 2017-01-01) y «campo a levantar» (desde
  2017-12-31), con «puesto» y «a levantar» desde 2005-01-02; `VACA` no tiene «a campo» ni «campo a levantar».
  Ovinos «en gancho» contado; `CORDERO` suma «a campo» (desde 2018-12-30) y «campo a levantar» (desde
  2021-01-03) a 30 días. Precios medidos: **0,431 a 6,722 USD/kg** (el máximo es cordero, 6,722316); el rango
  del lector es `0 < precio < 30`.
- **Columnas de porcentajes:** 19 en novillo/vaquillona, 17 en vaca, 12 en cordero y 8 en oveja; se validan sus
  cabeceras pero no se leen. Una participación medida llega a 105,6 % en cordero, así que no lleva rango de
  precio.
- **`Sem_Fin` no siempre son 6 días:** fila 58 de las tres hojas de bovinos: 2000-11-03 a 2000-12-09 (**36
  días**, fuera de secuencia: la fila siguiente empieza 2000-11-05); en `OVEJA`, 2021-11-07 termina 2021-11-14,
  el mismo día en que empieza la siguiente. Los bovinos tienen saltos de 2, 5, 14 y 28 días entre filas
  (2000-10 a 2001-05); `CORDERO` y `OVEJA` son semanales corridas (7 días). No se exige continuidad.
- **`Año`, `Mes` y `Sem` no son el período:** en `NOVILLO` (1.403 filas), `Año` aparece en 27 filas, `Mes` en
  802 y no es el mes de inicio en 222 (la semana que empieza el 2000-01-30 dice 2), y `Sem` no es la semana ISO
  (coincide con `isocalendar()` en 50 de 1.403). El período sale sólo de `Sem_Inicio`.
- **«En pie» vs «4ta balanza» no son comparables:** el novillo en 4ta balanza contado cuesta entre 1,77 y 1,95
  veces el novillo en pie en 1.403 semanas; la vaca entre 1,84 y 2,12 (1.404) y la vaquillona entre 1,78 y 2,04
  (1.404). Tampoco son comparables contado con corrientes a 45 o 30 días.

## Contrato y rechazos

`leer()` devuelve `{"filas", "sin_fecha", "desde", "hasta"}`. Cada fila tiene 11 columnas: `producto`,
`semana_inicio`, `semana_fin`, `en_pie_usd_kg`, `en_predressing_usd_kg`, `en_4ta_balanza_usd_kg`,
`en_gancho_usd_kg`, `corriente_a_campo_usd_kg`, `corriente_puesto_usd_kg`, `corriente_a_levantar_usd_kg` y
`corriente_campo_a_levantar_usd_kg`; las columnas que no existen en una hoja y las celdas vacías son `None`.

Rechaza (`HaciendaSemanalInvalida`): hoja faltante, cabecera de grupo/subgrupo/unidad/nombres que no coincide
(corrida o renombrada), `Sem_Fin` no fecha o no posterior a `Sem_Inicio`, semana repetida o fuera de orden,
precio `<= 0`/`>= 30`/infinito/`NaN`/booleano/texto, y hoja con menos de 100 semanas.

## Verificación

- 31 tests sin red y 1 `red` (forma y fecha mínima, sin sha exacto: la URL se reescribe cada semana).
- `python -m uydatos.verificar inac_hacienda_semanal`: 5.788 filas, 11 columnas, 1.151.501 bytes, sha256
  `f355b2f1387b…`; la fila quedó en `docs/fuentes.json`.
