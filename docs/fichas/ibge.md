# `uydatos.ibge`

- **Tipo:** `url`
- **Medido:** 2026-10-17
- **Fuente:** API SIDRA del IBGE
- **Qué trae:** IPCA de Brasil, número-índice

## Trampa principal

La tabla trae varias variables; una variación leída como índice no da error.

## Línea de base (informe del 2026-12-14)

564 filas · 171012 bytes · `sha256:e16c5d12c55a51cf5a0335626d88bbc0557b5b98c39a03e9291edb2b6495aade`

Columnas: `periodo`, `valor`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ibge bajar datos/ipca.json
```

[Referencia de la API](../referencia.md)

