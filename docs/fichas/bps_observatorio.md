# `uydatos.bps_observatorio`

- **Tipo:** `url`
- **Medido:** 2026-12-13
- **Fuente:** BPS, Observatorio «BPS en Cifras» (API JSON)
- **Qué trae:** Menú, paneles e indicadores (jubilaciones, pensiones, cotizantes) del tablero

## Trampa principal

El menú trae días conmemorativos y nodos de prueba; de los 118 bloques de los paneles solo 16 devuelven datos (el resto, lista vacía) y la página 2 del bloque 2 también viene vacía; las respuestas son de Elasticsearch y el payload está en `_source`.

## Línea de base (informe del 2026-12-14)

91 filas · 16000 bytes · `sha256:05d008f9e817d2e27922c99bd3e4737cb973962d4f570eff6743aecacd71d37f`

Columnas: `id`, `padre`, `orden`, `nombre`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.bps_observatorio bajar datos/menu.json menu && python -m uydatos.bps_observatorio leer datos/menu.json
```

[Referencia de la API](../referencia.md)

