# `uydatos.inale_precio_industria`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INALE, precio de venta de la industria por leche equivalente (XLSX del sitio)
- **Qué trae:** Precio por litro de leche equivalente (promedio, mercado interno y exportación) en US$ y en pesos, con el tipo de cambio, mes por mes desde 2016-01

## Trampa principal

La página «precio en tambo» enlaza el precio de venta de la industria por destino; la tabla está en la hoja Listado Datos con la cabecera en la fila 13 y la fecha en la columna B; el precio en $ no siempre es el de US$ por el tipo de cambio (2021-04 interno: 22,76 en vez de 28,10).

## Línea de base (informe del 2026-12-14)

130 filas · 113881 bytes · `sha256:85cb7ae841fdb54d6bd88f92cc57e75813a0c7835f6c836d44be71c4d9eb7d4a`

Columnas: `mes`, `tipo_cambio`, `promedio_usd`, `promedio_pesos`, `interno_usd`, `interno_pesos`, `exportacion_usd`, `exportacion_pesos`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.inale_precio_industria bajar datos/precio_industria.xlsx && python -m uydatos.inale_precio_industria ver datos/precio_industria.xlsx 2026-01 2026-10
```

[Referencia de la API](../referencia.md)

