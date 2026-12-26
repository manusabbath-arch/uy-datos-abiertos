# `uydatos.mides`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-17
- **Fuente:** MIDES, catálogo de datos abiertos
- **Qué trae:** Los 1.869 indicadores de la organización, todos con la misma forma: dimensión libre y `año, valor` al final

## Trampa principal

El CSV viene en cp1252, no en UTF-8: leerlo mal convierte la ñ en basura y no falla.

## Línea de base (informe del 2026-12-14)

necesita un número de indicador

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.mides listar
```

[Referencia de la API](../referencia.md)

