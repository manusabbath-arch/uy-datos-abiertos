# `uydatos.ine_ims`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** INE, planilla del Índice Medio de Salarios (`www5.ine.gub.uy`)
- **Qué trae:** El IMS nominal mes por mes desde 1968, base julio 2008 = 100

## Trampa principal

Es un .xls con fechas como seriales de Excel, base julio 2008 = 100 para toda la serie, los últimos meses redondeados, y es nominal: no descuenta la inflación.

## Línea de base (informe del 2026-12-14)

706 filas · 144384 bytes · `sha256:4c9392c8b001dc57d4aa0dd9f32eb9b1adff9ac6e7cdec456a4cabd4f79dabe3`

Columnas: `fecha`, `valor`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ine_ims bajar datos/ims.xls && python -m uydatos.ine_ims ver datos/ims.xls 2025-10 2026-10
```

[Referencia de la API](../referencia.md)

