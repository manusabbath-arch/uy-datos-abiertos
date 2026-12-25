# `uydatos.indec`

- **Tipo:** `url`
- **Medido:** 2026-10-17
- **Fuente:** API de series de datos.gob.ar
- **Qué trae:** IPC nacional de Argentina, base dic-2016

## Trampa principal

La API sigue sirviendo las bases 2003 y 2008, discontinuadas.

## Línea de base (informe del 2026-12-14)

119 filas · 4321 bytes · `sha256:68bd3e1b148edd9ca0090ce24f400854d276cff4949f5b9be41b5200606e8b45`

Columnas: `periodo`, `valor`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.indec bajar datos/ipc_ar.json
```

[Referencia de la API](../referencia.md)

