# `uydatos.inale_leche`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** INALE, remisión a planta y composición de la leche (XLS del sitio)
- **Qué trae:** Litros, kilos de sólidos, grasa y proteína de la leche remitida a plantas, mes por mes desde 2002

## Trampa principal

La URL del .xls lleva el año y mes de subida y cambia cada mes; los sólidos son una cuenta (litros x 1,03 x (grasa + proteína)); una parte de la serie es estimada y no dice qué meses.

## Línea de base (informe del 2026-12-14)

299 filas · 165888 bytes · `sha256:05531a0142b8a51c4fd72fe5ba3f21c38b976d0286a64fed5228590b990abb3d`

Columnas: `mes`, `litros`, `solidos_kg`, `grasa`, `proteina`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.inale_leche bajar datos/remision.xls && python -m uydatos.inale_leche ver datos/remision.xls 2025-10 2026-10
```

[Referencia de la API](../referencia.md)

