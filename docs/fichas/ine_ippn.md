# `uydatos.ine_ippn`

- **Tipo:** `url`
- **Medido:** 2026-12-18
- **Fuente:** INE, planilla del IPPN (`www5.ine.gub.uy`)
- **Qué trae:** El Índice de Precios al Productor de Productos Nacionales mes por mes desde 2024-10, general y 60 códigos CIIU, base octubre 2024 = 100

## Trampa principal

Cuatro meses vienen como texto («set-26») y el secreto estadístico es «(s)», que no es un cero.

## Línea de base (informe del 2026-12-14)

1586 filas · 29344 bytes · `sha256:23ca6024d4d9f3cbcf58a8317ae909a810e5b93ca74ff5f9e01f480f5be83299`

Columnas: `periodo`, `codigo`, `indice`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ine_ippn bajar datos/ippn.xlsx && python -m uydatos.ine_ippn ver datos/ippn.xlsx 01 2025-10 2026-10
```

[Referencia de la API](../referencia.md)

