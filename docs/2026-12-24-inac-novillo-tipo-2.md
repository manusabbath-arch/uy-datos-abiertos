# Valor del Novillo Tipo 2.0 de INAC: medición del 24/12/2026

Lector: `uydatos.inac_novillo_tipo_2`. Página: <https://www.inac.uy/innovaportal/v/5690/37/innova.bs/valor-novillo-tipo>,
titulada «Valor Novillo Tipo». Enlaza dos planillas: la serie 2.0 (este lector) y la serie 2007-2021
(`uydatos.inac_novillo_tipo`, archivo 5689, que no se tocó). El detalle de las trampas está en el docstring del
módulo; acá queda lo medido y cómo reproducirlo.

## Archivo

| recurso | bytes | filas de datos | sha256 |
|---|---|---|---|
| `evolucion-novillo-tipo.xls` | 83.456 | 58 | `7edee755f6fe4cb5eac7b2b2beab22f71a873b5f1a0370f872d27bc9a1a716fa` |

- URL: <https://www.inac.uy/innovaportal/file/21699/1/evolucion-novillo-tipo.xls> (HTTP 200,
  `application/vnd.ms-excel;charset=UTF-8`).
- Formato: `.xls` OLE/BIFF de verdad (firma `D0 CF 11 E0 A1 B1 1A E1`), no un XLSX renombrado. Una sola hoja,
  `Novillo Tipo`, de 66 filas por 4 columnas: ocho filas de cabecera y 58 de datos.
- Cabecera: fila 5 `SERIE VALOR NOVILLO TIPO`; fila 7 con `Valor Novillo Tipo`, `Valor de Hacienda` y
  `Valor Agregado Industrial`; fila 8 con `MES` y `USD/Cab` tres veces. Los datos empiezan en la fila 9.

## Resultados medidos

- 58 meses seguidos, de 2022-01 a 2026-10, todos día 1, sin huecos ni repetidos. 174 celdas de montos, ninguna
  vacía.
- Rangos medidos en USD/Cab: total 1.318 a 2.212; hacienda 947 a 1.783; valor agregado industrial 213 a 497.
- En 3 de los 58 meses el total no cierra al centavo con sus dos partes (decimales de la fuente, no se
  recalcula):
  - 2022-05: total 1.869,5149798949647 contra 1.544,4 + 326 = −0,885 USD.
  - 2024-01: total 1.366 contra 1.015 + 350,804920351717 = +0,195 USD.
  - 2025-07: total 1.725 contra 1.454,44 + 271 = −0,44 USD.
- El informe PDF de la serie (`informe-novillo-tipo-2.0.pdf`, actualizado el 15/12/2026, enlazado desde
  `v/21477`) publica **noviembre de 2026** en 2.207 USD/cabeza, hacienda 1.783 (81 %) y valor agregado
  industrial 424 (19 %). La planilla medida el 24/12/2026 termina en **octubre de 2026**: 2.212 / 1.783 / 429.
  El PDF y la planilla son coherentes (2.207 es −0,2 % contra 2.212); el lector no adelanta el mes del PDF.

## Las trampas

- Las fechas son seriales de Excel (`44562.0` = 2022-01-01, `46296.0` = 2026-10-01), sin formato de fecha.
- La cabecera ocupa ocho filas y se verifica el texto exacto de nombres y unidades.
- El total no siempre suma las dos partes al centavo (3 filas con decimales).
- La planilla va un mes atrás del informe PDF.
- Los términos y condiciones del portal de INAC restringen la redistribución
  (<https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac>):
  el lector es local, no se publica una URL con los datos y en `docs/licencias.json` la licencia queda en `null`.

## Verificación

- 24 tests sin red y 1 `red` contra la fuente real (`verificar_real`).
- Fixture real: `tests/fixtures/inac_novillo_tipo_2_2022_2026.xls` (83.456 bytes, mismo sha256).
- Línea de base del 24/12/2026: 58 filas, 4 columnas (`mes`, `valor_novillo_tipo`, `valor_hacienda`,
  `valor_agregado_industrial`), 83.456 bytes.
