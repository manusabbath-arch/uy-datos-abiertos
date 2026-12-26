# `uydatos.tanques_im`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo
- **Qué trae:** Nivel de los tanques de la red de saneamiento de Montevideo
- **Datasets:** `intendencia-montevideo-nivel-de-tanques`

## Trampa principal

Un 0 no es tanque vacío (Viera marca 0 en todas sus lecturas), la unidad no está declarada y el semestre pesa 47 MB: se lee en streaming.

## Línea de base (informe del 2026-12-14)

7 filas · 237521 bytes · `sha256:ee20229a0466e2dca72fb475434f2bcfb45c976f6bf7190cfc0ccc7373383db9`

Columnas: `fecha`, `estacion`, `lon`, `lat`, `nivel`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-nivel-de-tanques` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.tanques_im bajar datos/tanques && python -m uydatos.tanques_im ultimo datos/tanques/ultimas_24h.csv
```

[Referencia de la API](../referencia.md)

