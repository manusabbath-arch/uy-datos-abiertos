# Precio de venta de la industria láctea por leche equivalente: medición (2026-12-24)

Lector: `uydatos.inale_precio_industria`. Página: <https://www.inale.org/estadisticas/precio-al-productor-y-composicion-de-la-leche/>.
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

## Verificación

- 18 tests sin red, 1 `red` contra el archivo real (`verificar_real`).
- `python -m uydatos.verificar inale_precio_industria`: 130 filas, 8 columnas, 113.881 bytes, sha256 85cb7ae8…
