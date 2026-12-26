# Evolución semanal de exportaciones de INAC (IMEx): medición (2026-12-24)

Lector: `uydatos.inac_imex_semanal`. Página: <https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios>.
Archivo: <https://www.inac.uy/innovaportal/file/9799/1/evolucion-semanal-de-exportacion.xlsx>.
El detalle de cada hallazgo está en el docstring del módulo; acá queda lo medido y cómo reproducirlo.

## La fuente

- INAC publica la evolución semanal de las exportaciones del sector cárnico en un XLSX que **reescribe
  semanalmente en la misma URL** (HTTP 200 al medir). No está en el catálogo nacional de datos abiertos.
- La serie es el **denominador del RHE (Relación Hacienda/Exportación)**: el valor unitario de exportación
  (`USD / Ton PC` y su media móvil de 30 días) es contra lo que se relaciona el precio de la hacienda.
- Sin fecha de corte independiente: la celda «Fecha de actualización» (B5) decía 2026-12-16 mientras la
  última semana de la serie es 2026-12-19. Esa celda no se usa; manda la última fila.
- **Términos de INAC:** no declara licencia; sus
  [términos y condiciones](https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac)
  prohíben descargar, publicar, reproducir, distribuir o explotar comercialmente los contenidos sin permiso
  previo por escrito. El lector es **local**, no se publica una copia ni un servicio con los datos; el sello
  deja `licencia=None` y `licencia_url` apunta a los términos.

## Archivo

| recurso | bytes | filas x columnas | sha256 |
|---|---|---|---|
| `evolucion-semanal-de-exportacion.xlsx` | 281.329 | 1.330 x 23 en `INAC` (1.303 filas de datos en A-N) | `5a546d658041d68ad10f76756fc89d830197ca639964e647cbf23480848ed6e9` |

XLSX (ZIP OOXML), sin codificación ni delimitador de texto. Una hoja `INAC`. Las filas 1-8 son título,
«Desde año 2002», fecha de actualización y dos cabeceras (filas 7 y 8); los datos van de la fila 9 a la 1311.
Las filas 1312-1330 y las columnas O-W son formato vacío: la hoja declara 1.330 x 23, pero los datos viven
en A-N.

## Columnas

| Columna | Fila 7 (grupo) | Fila 8 (unidad) | Clave del lector |
|---|---|---|---|
| A | `Producto` | `Semana al...` | `semana` (`AAAA-MM-DD`, sábado) |
| B | `CARNE BOVINA` | `M USD` | `bovina_musd` |
| C | `CARNE BOVINA` | `Ton PC` | `bovina_ton_pc` |
| D | `CARNE BOVINA` | `USD / Ton PC` | `bovina_usd_ton_pc` |
| E | `CARNE BOVINA` | `USD / Ton PC móvil 30 días` | `bovina_usd_ton_pc_movil_30d` |
| F | `CARNE OVINA` | `M USD` | `ovina_musd` |
| G | `CARNE OVINA` | `Ton PC` | `ovina_ton_pc` |
| H | `CARNE OVINA` | `USD / Ton PC` | `ovina_usd_ton_pc` |
| I | `CARNE OVINA` | `USD / Ton PC móvil 30 días` | `ovina_usd_ton_pc_movil_30d` |
| J | `OTROS PRODUCTOS` | `M USD` | `otros_musd` |
| K-M | `OTROS PRODUCTOS` | vacías | no son datos |
| N | `Total` | `M USD` | `total_musd` |

## Resultados medidos

- **1.303 semanas**, todos sábados, corridas cada 7 días, de **2002-01-05 a 2026-12-19**. Sin huecos ni
  repetidas. Años de 52 semanas salvo **53** en 2005, 2011, 2016 y 2022; 2026 tiene 51 hasta el 19/12.
- **Tres filas con la ovina vacía:** 2003-07-19 y 2003-09-06 no traen ninguno de sus cuatro datos; 2026-07-04
  no trae `M USD`, `Ton PC` ni `USD / Ton PC`, pero sí la móvil de 30 días (`6419,335048225874`). Un vacío es
  `None`, nunca 0. No hay ningún cero en la serie.
- **«Ton PC» está en miles de toneladas** aunque el encabezado no lo diga: `M USD × 1.000.000 /
  (Ton PC × 1.000)` reproduce `USD / Ton PC` en las 1.303 filas (diferencia máxima medida 9,1e-13).
- **El Total (N) suma las tres categorías** en las 1.303 filas (diferencia máxima 1,5e-11); en las tres filas
  sin ovina suma bovina + otros.
- **La media móvil de 30 días viene publicada** y ya trae valor en la primera fila (2002-01-05: bovina
  1239,737706; ovina 1499,294326) sin historia anterior en el archivo; no se recalcula ni se interpola.
- Extremos medidos: M USD de 5,635 a 96.323,6266; Ton PC de 5,21 a 19.861,5395; USD/Ton PC de 729,2466 a
  10.543,3512; móvil de 30 días de 904,8689 a 7.968,3881.
- Los importes son millones de USD corrientes y las toneladas, peso carcasa; no se deflactan ni se convierten.

## Trampas y contrato

- **Dos cabeceras y tres columnas vacías en medio.** Bajo `OTROS PRODUCTOS` hay tres columnas vacías (K-M) y
  solo se publica su `M USD` (J); el `Total` está en N, separado por el hueco. El lector verifica el texto
  exacto de las filas 7 y 8 en las 14 posiciones (incluidas las vacías) y rechaza datos después de N: una
  columna corrida o una categoría nueva rechaza en vez de leer otro importe como otra carne.
- **Cadencia semanal con años de 53.** Se rechaza una fecha que no es sábado, repetida, fuera de orden o con
  hueco de una semana; no se asume 52 semanas por año.
- **La fecha de actualización de la hoja no manda:** 2026-12-16 contra una última semana 2026-12-19.
- **Rechazos (`InacImexInvalido`, hereda de `DatosInvalidos`):** hoja `INAC` ausente, título o «Desde año 2002»
  distintos, cabeceras corridas, datos después de N, fecha inválida/con hora/no sábado, semana repetida, fuera
  de orden o faltante, valor no numérico/infinito/booleano o fuera de `(0, máximo amplio)` (1.000.000 para
  M USD y Ton PC, 100.000 para USD/Ton PC). Una fila sin fecha no es dato: se saltea.

## Verificación

- 40 tests sin red y 1 `red` contra la fuente real. El `red` exige forma (1.303 filas, 11 columnas) y que la
  última semana no retroceda de 2026-12-19: **no** un sha256 exacto, porque la URL se reescribe cada semana.
- Fixture real: `tests/fixtures/inac_imex_semanal.xlsx` (281.329 bytes, mismo sha256).
- `python -m uydatos.verificar inac_imex_semanal`: 1.303 filas, 11 columnas, 281.329 bytes, sha256 `5a546d65…`;
  la fila quedó en `docs/fuentes.json` en orden alfabético y en `docs/licencias.json` con `licencia: null` y
  `licencia_url` a los términos de INAC.
