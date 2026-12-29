# `uydatos.inale_precio_industria`

- **Tipo:** `url`
- **Medido:** 2026-12-29
- **Fuente:** INALE, precio de venta de la industria por leche equivalente (XLSX del sitio)
- **Qué trae:** Precio por litro de leche equivalente (promedio, mercado interno y exportación) en US$ y en pesos, con el tipo de cambio, mes por mes desde 2016-01

## Trampa principal

La página «precio en tambo» enlazó este archivo por error hasta diciembre de 2026, con un mes más que la página de la industria; la tabla está en la hoja Listado Datos con la cabecera en la fila 13 y la fecha en la columna B; el precio en $ no siempre es el de US$ por el tipo de cambio (2021-04 interno: 22,76 en vez de 28,10).

## Línea de base (informe del 2026-12-14)

129 filas · 113699 bytes · `sha256:3ad00ec752d16bf92e218b7a88363db3188c2d09a09c2e9b9ce6d7c8abc4bb5d`

Columnas: `mes`, `tipo_cambio`, `promedio_usd`, `promedio_pesos`, `interno_usd`, `interno_pesos`, `exportacion_usd`, `exportacion_pesos`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.inale_precio_industria bajar datos/precio_industria.xlsx && python -m uydatos.inale_precio_industria ver datos/precio_industria.xlsx 2026-01 2026-10
```

[Referencia de la API](../referencia.md)

