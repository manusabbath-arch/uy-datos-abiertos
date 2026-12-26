# `uydatos.catalogo`

- **Tipo:** `url`
- **Medido:** 2026-10-17
- **Fuente:** catalogodatos.gub.uy (CKAN)
- **Qué trae:** URLs vigentes de los recursos de un dataset

## Trampa principal

Las URLs de descarga cambian cuando el organismo resube un archivo.

## Línea de base (informe del 2026-12-14)

no es una fuente: se mide con `python -m uydatos.catalogo --faltantes`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.catalogo inia-precipitacion-temps-extremas-sg
```

[Referencia de la API](../referencia.md)

