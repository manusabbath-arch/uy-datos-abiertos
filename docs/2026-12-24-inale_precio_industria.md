# Precio de venta de la industria láctea por leche equivalente: medición (2026-12-24)

Lector: `uydatos.inale_precio_industria`. Página: <https://www.inale.org/estadisticas/precios-recibidos-por-la-industria-por-leche-comercializada/>
(desde el 29/12/2026; ver la corrección más abajo).
El detalle de cada hallazgo está en el docstring del módulo; acá queda lo medido y cómo reproducirlo.

## Archivo

| recurso | bytes | filas | sha256 |
|---|---|---|---|
| `Precios-por-litro-LE-Industria-revision-2018.xlsx` (uploads/2026/12) | 113.881 | 130 | `85cb7ae841fdb54d6bd88f92cc57e75813a0c7835f6c836d44be71c4d9eb7d4a` |

XLSX con cinco hojas (`Promedio`, `Mercado Interno`, `Exportación`, `Listado Datos`, `Metodología de cálculo`);
la serie está en `Listado Datos`, columnas B–I, cabecera en la fila 13.

## Resultados medidos

- 130 meses seguidos, de 2016-01 a 2026-10, sin huecos ni repetidos, completos (0 celdas vacías).
- La página se titula «Precio de la leche en tambo y composición», pero el enlace «Descargar estadística» apunta
  al precio de venta de **la industria** por destino (US$/lt de leche equivalente), no al precio al productor.
- Columnas en $ son fórmulas `=US$*$TC`: 99 % de las celdas cierran dentro del 1 %. Excepciones escritas a mano:
  2021-04 mercado interno $ = 22,7587 (US$ 0,6373 × 44,09 = 28,10); 2021-05 exportación $ = 22,7587
  (US$ 0,4945 × 43,985 = 21,75); 2023-05 promedio $ = 25,4695 (US$ 0,66 × 39,09 = 25,80).
- La hoja `Promedio` mezcla años numéricos y en texto (`'2020'`, `'2021'`); no se usa.
- La cabecera publicada trae espacios dobles en «interno  en» y «exportación  en»; se normaliza.
- El nombre del archivo dice «revision-2018» pero la serie arranca en 2016-01.

## Corrección del 29/12/2026

La medición de arriba salió de <https://www.inale.org/estadisticas/precio-al-productor-y-composicion-de-la-leche/>, que
enlazaba el archivo por error. El 28/12 todavía lo hacía; el 29/12 ya enlaza `Precio-leche-en-tambo-y-composicion.xlsx`,
y el lector fallaba con «0 enlaces». La página propia del dato es la que figura al principio.

| subida | la enlaza | bytes | meses | sha256 |
|---|---|---|---|---|
| `uploads/2026/10` | la página de la industria | 113.699 | 129 (hasta 2026-09) | `3ad00ec752d16bf92e218b7a88363db3188c2d09a09c2e9b9ce6d7c8abc4bb5d` |
| `uploads/2026/12` | ninguna de las páginas de estadísticas revisadas | 113.881 | 130 (hasta 2026-10) | `85cb7ae841fdb54d6bd88f92cc57e75813a0c7835f6c836d44be71c4d9eb7d4a` |

Los 129 meses que comparten son idénticos. El lector usa la subida que enlaza su página.

## Verificación

- 18 tests sin red, 1 `red` contra el archivo real (`verificar_real`).
- `python -m uydatos.verificar inale_precio_industria`: 130 filas, 8 columnas, 113.881 bytes, sha256 85cb7ae8…
