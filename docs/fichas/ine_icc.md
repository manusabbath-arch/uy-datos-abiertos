# `uydatos.ine_icc`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** INE, planilla del Índice de Costo de la Construcción de Vivienda (`www5.ine.gub.uy`)
- **Qué trae:** El ICCV general, con participación pública y privado, mes por mes (la serie pública desde 1976), base junio 2023 = 100

## Trampa principal

La serie desde 1976 es la de participación pública, no el índice general (nace en 2023); hay una serie oficial y otra recalculada por el laudo; meses de 2017 corregidos; base junio 2023 = 100.

## Línea de base (informe del 2026-12-14)

610 filas · 77113 bytes · `sha256:d918b37e338684b9830d6e8cdef2c496b0d995b9e3f20ebfe7f80972e97a0849`

Columnas: `fecha`, `valor`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ine_icc bajar datos/icc.xlsx && python -m uydatos.ine_icc ver datos/icc.xlsx iccv_pu 2025-10 2026-10
```

[Referencia de la API](../referencia.md)

