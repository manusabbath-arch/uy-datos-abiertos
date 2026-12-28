# `uydatos.ciclovia`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-28
- **Fuente:** Intendencia de Montevideo
- **Qué trae:** Bicicletas por hora y por sentido en una ciclovía de Montevideo, desde agosto de 2024
- **Datasets:** `intendencia-montevideo-conteo-ciclovia`

## Trampa principal

Es un solo punto de conteo. Un día sin filas no es un día sin bicicletas, y hay horas de día en cero que parecen cortes de la cámara.

## Línea de base (informe del 2026-12-14)

8338 filas · 164339 bytes · `sha256:9a4f0dbe1992efd9aff7201b826b186ed34806ea76dc3ed95c3cbd10e99a5916`

Columnas: `fecha`, `hora`, `hacia_ciudad_vieja`, `hacia_tres_cruces`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-conteo-ciclovia` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.ciclovia bajar datos/ciclovia.csv && python -m uydatos.ciclovia dias datos/ciclovia.csv --formato csv
```

[Referencia de la API](../referencia.md)

