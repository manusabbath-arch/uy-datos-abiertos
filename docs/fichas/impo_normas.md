# `uydatos.impo_normas`

- **Tipo:** `url`
- **Medido:** 2026-12-13
- **Fuente:** IMPO, datos abiertos JSON
- **Qué trae:** El texto oficial de una norma por tipo, año y número, con su articulado

## Trampa principal

Un número inexistente contesta 200 con HTML (no 404), el JSON no es UTF-8 sino ISO-8859-1, y la búsqueda por texto ya no existe como JSON: /bases/search redirige a Google CSE y /bases es HTML.

## Línea de base (informe del 2026-12-14)

1 filas · 1149 bytes · `sha256:d0808c14c938a26073ecdd289bd041d317e1702aaef1f4c4ecd11d71cae983e6`

Columnas: `numero`, `titulo`, `texto`, `notas`, `url`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.impo_normas bajar datos/ley-19850.json leyes 2019 19850 && python -m uydatos.impo_normas leer datos/ley-19850.json
```

[Referencia de la API](../referencia.md)

