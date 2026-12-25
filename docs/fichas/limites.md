# `uydatos.limites`

- **Tipo:** `url`
- **Medido:** 2026-10-17
- **Fuente:** INE, vía la IDE y el MIDES (WFS)
- **Qué trae:** Los 19 departamentos y las 652 localidades, con población y viviendas 2023, y en cuál cae un punto

## Trampa principal

Hay 20 polígonos de departamentos: uno es el límite contestado con Brasil, con el código de Artigas. Sin srsName=EPSG:4326 la capa llega en metros y ningún punto cae adentro.

## Línea de base (informe del 2026-12-14)

20 filas · 4709102 bytes · `sha256:d2908d43c24366a8f5e6693a8a941100ab980199bc3c676a41a22fad9dbb2ba5`

Columnas: `codigo`, `nombre`, `departamento`, `tipo`, `datos`, `bbox`, `poligonos`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.limites bajar departamentos datos/limites
```

[Referencia de la API](../referencia.md)

