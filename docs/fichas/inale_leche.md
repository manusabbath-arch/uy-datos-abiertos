# `uydatos.inale_leche`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** INALE, remisión a planta y composición de la leche (XLS del sitio)
- **Qué trae:** Litros, kilos de sólidos, grasa y proteína de la leche remitida a plantas, mes por mes desde 2002

## Trampa principal

La URL del .xls lleva el año y mes de subida y cambia cada mes; los sólidos son una cuenta (litros x 1,03 x (grasa + proteína)); una parte de la serie es estimada y no dice qué meses.

## Línea de base (informe del 2026-12-14)

298 filas · 165376 bytes · `sha256:b6a6341e6c0bd5af3396b4b2f73f380f9f280906f83875fe0f819de155e6463e`

Columnas: `mes`, `litros`, `solidos_kg`, `grasa`, `proteina`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.inale_leche bajar datos/remision.xls && python -m uydatos.inale_leche ver datos/remision.xls 2025-10 2026-10
```

[Referencia de la API](../referencia.md)

