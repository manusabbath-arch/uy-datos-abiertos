# `uydatos.inumet_avisos`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** INUMET, `inumet.gub.uy/tiempo/avisos`
- **Qué trae:** Los avisos meteorológicos vigentes (JSON del sitio, sin histórico)

## Trampa principal

El texto viene escapado dos veces (`&nbsp;` hace de separador de párrafos), `active` es texto y `due_date` no trae hora. Una lista vacía no prueba calma: es lo que el sitio publica.

## Línea de base (informe del 2026-12-14)

una lista vacía es legítima (sin avisos vigentes): `_forma` la rechazaría y el CI se pondría rojo por buen tiempo, un rojo del clima y no de la fuente. La forma la fija `tests/test_inumet_avisos.py`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.inumet_avisos bajar datos/avisos.json && python -m uydatos.inumet_avisos ver datos/avisos.json
```

[Referencia de la API](../referencia.md)

