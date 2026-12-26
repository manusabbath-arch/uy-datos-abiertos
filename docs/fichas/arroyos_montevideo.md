# `uydatos.arroyos_montevideo`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo, monitoreo
- **Qué trae:** Calidad de agua en los arroyos de Montevideo
- **Datasets:** `intendencia-montevideo-monitoreo-de-calidad-en-los-cuerpos-de-agua`

## Trampa principal

La fuente no declara unidades, trae 32 de los 65 puntos de la ficha, `nombre_arroyo` es el curso de la cuenca, el ISCA falta en 380 de 1.146 filas y su último dato es de julio de 2026.

## Línea de base (informe del 2026-12-14)

1146 filas · 100054 bytes · `sha256:771b92ddacc06d590d3cc165440755934ef420d7b46e57f5e1ce6e9b6afdeb9c`

Columnas: `fecha`, `estacion`, `arroyo`, `temperatura`, `ph`, `ce`, `od`, `dbo`, `dqo`, `sst`, `amonio`, `fosforo_total`, `nitrogeno_total`, `cromo`, `plomo`, `coliformes_fecales`, `nh3`, `isca`, `tensoactivos`, `en_piso`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-monitoreo-de-calidad-en-los-cuerpos-de-agua` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.arroyos_montevideo ultimo datos/arroyos/arroyos_montevideo.csv
```

[Referencia de la API](../referencia.md)

