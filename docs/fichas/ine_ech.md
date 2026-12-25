# `uydatos.ine_ech`

- **Tipo:** `url`
- **Medido:** 2026-12-13
- **Fuente:** INE, planilla de la ECH (`www5.ine.gub.uy`)
- **Qué trae:** La tasa de desempleo por área geográfica (total país, Montevideo, interior y dos tamaños de localidad), mensual, trimestral y anual, desde 2006

## Trampa principal

La hoja declara 16.384 columnas y leerla sin tope pide 1,8 GB; las tres frecuencias están apiladas y el trimestre no se recalcula con los meses redondeados; las notas numeran 22 revisiones.

## Línea de base (informe del 2026-12-14)

15 filas · 3550161 bytes · `sha256:12778e5d7e5aea916941b1302171f5bacf7111ec871e93a073a3ccc855b81d4a`

Columnas: `zona`, `zona_etiqueta`, `frecuencia`, `puntos`, `sin_dato`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ine_ech bajar datos/ech0013.xlsx && python -m uydatos.ine_ech ver datos/ech0013.xlsx
```

[Referencia de la API](../referencia.md)

