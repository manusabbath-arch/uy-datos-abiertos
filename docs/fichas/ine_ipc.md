# `uydatos.ine_ipc`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** INE, planilla del IPC (`www5.ine.gub.uy`)
- **Qué trae:** El IPC del total del país mes por mes desde 1937, base octubre 2022 = 100

## Trampa principal

Base octubre 2022 = 100 para toda la serie (1937 vale 1,6e-7); la hoja no es una tabla limpia y un mes que falta rompe los cocientes. Los espejos del catálogo llevan años congelados.

## Línea de base (informe del 2026-12-14)

1073 filas · 165436 bytes · `sha256:74c22b61a0ecd2592a6db35a4607c4c263bad5a9f79b91945b5a9202f5108680`

Columnas: `fecha`, `valor`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ine_ipc bajar datos/ipc.xlsx && python -m uydatos.ine_ipc ver datos/ipc.xlsx 2025-10 2026-10
```

[Referencia de la API](../referencia.md)

