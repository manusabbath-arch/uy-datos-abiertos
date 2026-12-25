# `uydatos.inale_poder_compra`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INALE, índice de poder de compra de la leche (XLSX del sitio)
- **Qué trae:** El poder de compra de la leche en pesos y en dólares, con base marzo 2014 y marzo 2024, mes por mes desde 2014-03

## Trampa principal

La URL del .xlsx cambia con el año y mes de subida; la hoja Poder de Compra tiene dos bloques lado a lado (pesos y dólares) con cabecera idéntica y dos bases (marzo 2014 y marzo 2024), casi iguales pero distintos en 10 meses; la cabecera está en la fila 11.

## Línea de base (informe del 2026-12-14)

153 filas · 88677 bytes · `sha256:536cadd23412b2dfece4cc964a6aebe15f399c7e55ff57ce7d413e5898cad23a`

Columnas: `mes`, `poder_compra_pesos_2014`, `poder_compra_pesos_2024`, `poder_compra_usd_2014`, `poder_compra_usd_2024`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.inale_poder_compra bajar datos/poder_compra.xlsx && python -m uydatos.inale_poder_compra ver datos/poder_compra.xlsx 2026-01 2026-11
```

[Referencia de la API](../referencia.md)

