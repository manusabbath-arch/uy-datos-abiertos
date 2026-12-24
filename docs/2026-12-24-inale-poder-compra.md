# Índice de poder de compra de la leche de INALE: medición (2026-12-24)

Lector: `uydatos.inale_poder_compra`. Página: <https://www.inale.org/estadisticas/poder-de-compra-de-la-leche/>.
El detalle de cada hallazgo está en el docstring del módulo; acá queda lo medido y cómo reproducirlo.

## Archivo

| recurso | bytes | filas | sha256 |
|---|---|---|---|
| `Poder-de-Compra-de-la-Leche_Base_marzo-2024-1.xlsx` (uploads/2026/10) | 88.677 | 153 | `536cadd23412b2dfece4cc964a6aebe15f399c7e55ff57ce7d413e5898cad23a` |

XLSX con cinco hojas: `Poder de Compra` (186×13), `Indice de Costos` (181×13), `Indice de Precio` (164×10),
`ModelRiskDSN` (1×2) y `ModelRiskSYS1` (1×1). La serie está en `Poder de Compra`, columnas B–D y G–I, cabecera
en la fila 11 y datos desde la fila 12 hasta la 164 (el resto son filas vacías por formato).

## Resultados medidos

- 153 meses seguidos, de 2014-03 a 2026-11, sin huecos ni repetidos, completos (los cuatro valores presentes en
  los 153 meses), entre 59,4902 y 121,4994.
- Dos bloques lado a lado: B–D en pesos y G–I en dólares (E y F separan). En esta hoja la cabecera de los dos
  bloques es idéntica (`Mes/Año`, `Poder Compra marzo 2014`, `Poder Compra marzo 2024`), sin `($)` ni `(US$)`;
  las hojas `Indice de Costos` e `Indice de Precio` sí los etiquetan en el mismo orden y la fila 9 dice «en base
  a valores en pesos y dólares».
- Los bloques son casi iguales: en 143 meses coinciden; en 10 difieren, con un máximo de 0,0124 (2022-06: 98,8473
  en pesos contra 98,8349 en dólares, base 2024). 2015-10 base 2014: 63,3553 en pesos contra 63,3575 en dólares.
- Dos bases por bloque: marzo 2014 vale 100 en la base 2014 y 120,5603 en la base 2024; marzo 2024 vale 82,9461
  en la base 2014 y 100 en la base 2024. Las columnas base 2024 son fórmulas `=C*$D$132/$C$132` (fila 132 =
  2024-03) y algunas celdas base 2014 son la fórmula inversa; se leen los valores calculados del archivo.
- La página enlaza un solo `.xlsx`, bajo `wp-content/uploads/AAAA/MM/`; la URL cambia con el año y el mes de
  subida. Las hojas `ModelRiskDSN` y `ModelRiskSYS1` son restos de plantilla y no se leen.

## Verificación

- 23 tests sin red, 1 `red` contra el archivo real (`verificar_real`).
- `python -m uydatos.verificar inale_poder_compra`: 153 filas, 5 columnas, 88.677 bytes, sha256 536cadd2…
