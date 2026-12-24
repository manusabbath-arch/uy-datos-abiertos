# Novillo Tipo de INAC y spikes de RHE: medición del 24/12/2026

Lector nuevo: `uydatos.inac_novillo_tipo`. Las páginas de RHE bovinos y ovinos no tienen planilla
legible y no se escribió lector para ellas.

## Series de INAC medidas

| Página | HTTP | Tipo de contenido | Qué hay |
|---|---|---|---|
| RHE bovinos `https://www.inac.uy/innovaportal/v/15205/37/innova.bs/relacion-hacienda_exportacion---rhe-bovinos` | 200 | `text/html;charset=UTF-8` | Una página sin tablas HTML: un `<iframe>` de `app.powerbi.com` (el `src` viene cortado en el HTML como `https://app.powerbi.com/view?r=eyJrIj...OjR9`) y un enlace a un PDF (`monitoreo-ipx-hac-rhe.pdf`, 200, `application/pdf`). Sin XLSX ni CSV. |
| RHE ovinos `https://www.inac.uy/innovaportal/v/24311/37/innova.bs/relacion-hacienda_exportacion---rhe-ovinos` | 200 | `text/html;charset=UTF-8` | Igual: sin tablas HTML, un `<iframe>` de `app.powerbi.com` con el `src` cortado y un enlace a un PDF (`indicador-de-relaciones-de-precios-ovinos-imex-y-hacienda-noviembre-2026---publico.pdf`, 200, `application/pdf`). Sin XLSX ni CSV. |
| Novillo Tipo (índice) `https://www.inac.uy/innovaportal/v/2543/37/innova.bs/novillo-tipo` | 200 | `text/html;charset=UTF-8` | Índice: enlaza a «Novillo Tipo 2.0» (`v/21477`) y a «Novillo Tipo 2007 - 2021» (`v/21480`). No trae archivo propio. |
| Novillo Tipo 2.0 `https://www.inac.uy/innovaportal/v/21477/37/innova.bs/novillo-tipo-20` | 200 | `text/html;charset=UTF-8` | Enlaces a un informe PDF (`informe-novillo-tipo-2.0.pdf`, 200, `application/pdf`) y a una página de preguntas frecuentes. Sin planilla. |
| Novillo Tipo 2007 - 2021 `https://www.inac.uy/innovaportal/v/21480/37/innova.bs/novillo-tipo-2007---2021` | 200 | `text/html;charset=UTF-8` | Enlace directo a `serie-mensual-novillo-tipo-de-2007-al-2021.xls` (200, `application/vnd.ms-excel;charset=UTF-8`). Es la única planilla tabular de las series. |
| Precios e Indicadores `https://www.inac.uy/innovaportal/v/11034/37/innova.bs/precios-e-indicadores` | 200 | `text/html;charset=UTF-8` | Índice que apunta a las páginas anteriores y a precios de hacienda. |

Conclusión de los spikes: RHE bovinos y ovinos son **NO-GO** según la regla (solo PowerBI/PDF, sin
XLSX/CSV). Novillo Tipo 2007-2021 es **GO** por el `.xls`; Novillo Tipo 2.0 es NO-GO.

## El archivo del Novillo Tipo

- URL: `https://www.inac.uy/innovaportal/file/5689/1/serie-mensual-novillo-tipo-de-2007-al-2021.xls`
- Medido el 24/12/2026 (hora de Montevideo): 90.112 bytes, sha256
  `0dec4e4240769c593f38fab34353e1c92843a21ebc6c6b4bc9327bbdcbf9471c`.
- Formato: `.xls` OLE/BIFF de verdad (firma `D0 CF 11 E0 A1 B1 1A E1`), no un XLSX renombrado.
  Una hoja, `Novillo Tipo`, de 188 filas por 4 columnas.
- Cabecera: fila 5 `SERIE VALOR NOVILLO TIPO`; fila 7 con `Valor Novillo Tipo`, `Valor de Hacienda`
  y `Valor Agregado Industrial`; fila 8 con `MES` y `USD/Cab` tres veces. Los datos empiezan en la
  fila 9.
- 180 meses seguidos, de 2007-01 a 2021-12, todos día 1. 540 celdas de datos sin ningún vacío.
- Rangos medidos en USD/Cab: total 625 a 1.403; hacienda 477 a 1.233; valor agregado industrial
  121 a 400.
- El total difiere ±1 USD de la suma de sus dos componentes en 22 de 180 meses (por redondeo de la
  fuente): no se recalcula ni se exige la identidad.

## Las trampas

- Las fechas son seriales de Excel (`39083.0` = 2007-01-01, `44531.0` = 2021-12-01), sin formato de
  fecha.
- La cabecera ocupa ocho filas y se verifica el texto exacto de nombres y unidades.
- El total no siempre suma las dos partes (22 filas con ±1).
- La serie tabular termina en 2021; el sitio solo tiene un PDF para la versión 2.0.

## Verificación

- 24 tests sin red y 1 `red` contra la fuente real.
- Fixture real: `tests/fixtures/inac_novillo_tipo_2007_2021.xls` (90.112 bytes, mismo sha256).
- Línea de base del 24/12/2026: 180 filas, 4 columnas (`mes`, `valor_novillo_tipo`,
  `valor_hacienda`, `valor_agregado_industrial`), 90.112 bytes.
