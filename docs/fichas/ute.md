# `uydatos.ute`

- **Tipo:** `offline`
- **Medido:** 2026-12-31
- **Fuente:** UTE, pliego tarifario y feriados 2026 (offline)
- **Qué trae:** Bandas horarias (punta, llano, valle) y costo de energía de un CSV horario del portal de UTE, para TRS, TRD y TRT

## Trampa principal

Los feriados sin punta son los 15 días que publica UTE (incluye los laborables), no los 5 pagos; la punta se elige entre 17–21, 18–22 y 19–23 y el pliego no incluye IVA.

## Línea de base (informe del 2026-12-14)

no baja una fuente: calcula con el pliego y los feriados UTE medidos el 2026-12-31

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ute costo consumo.csv trt --formato json
```

[Referencia de la API](../referencia.md)

