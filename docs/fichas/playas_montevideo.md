# `uydatos.playas_montevideo`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo, SECCA
- **Qué trae:** Monitoreo del agua de las playas de Montevideo
- **Datasets:** `intendencia-montevideo-monitoreo-de-agua-de-playas`

## Trampa principal

Pocitos tiene dos puntos, una celda vacía es no medido, cianobacterias es texto y los enterococos no sirven para contralor: la fuente no publica la habilitación de cada playa.

## Línea de base (informe del 2026-12-14)

27738 filas · 2297700 bytes · `sha256:ac31810c04f96f39a7430c842ba75f74e05b2b487db7fbae48c9f2ec271ef678`

Columnas: `fecha`, `punto`, `lugar`, `playa`, `coliformes_ufc_100ml`, `salinidad_psu`, `temperatura_c`, `enterococos_ufc_100ml`, `turbidez_ntu`, `ph`, `cianobacterias`, `cianobacterias_estadio`, `representativo`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-monitoreo-de-agua-de-playas` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.playas_montevideo bajar datos/playas && python -m uydatos.playas_montevideo ultimo datos/playas/datos.csv
```

[Referencia de la API](../referencia.md)

