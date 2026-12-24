# `uydatos.camara_raciones`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** Cámara Mercantil de Productos del País, alimentos balanceados (XLSX del sitio)
- **Qué trae:** Precio por kilo en US$ de 20 raciones (aves, cerdos, terneros, lecheras, carneros, equinos), a retirar de planta

## Trampa principal

La URL es AAAA.MM.DD.xlsx (2025 trae un guion colgando); las celdas son texto «USD 0.492» o coma decimal; USD 0.000 es cero publicado; 2026-09-25 está duplicada; la hoja ENGLISH no se lee; el GET puede devolver WAF HTML en vez del XLSX.

## Línea de base (informe del 2026-12-14)

No figura en `docs/fuentes.json`.

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.camara_raciones bajar datos/raciones.xlsx && python -m uydatos.camara_raciones ver datos/raciones.xlsx 2026-12-18
```

[Referencia de la API](../referencia.md)

