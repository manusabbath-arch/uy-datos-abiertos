# `uydatos.lluvia_montevideo`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo, Red Meteorológica de Montevideo
- **Qué trae:** Red de pluviómetros de la Intendencia de Montevideo
- **Datasets:** `intendencia-montevideo-informacion-pluviometrica`

## Trampa principal

El valor es un acumulado diario que se reinicia a las 00:00 (no se suma), la unidad no está declarada y los años 2019 a 2023 son .rar.

## Línea de base (informe del 2026-12-14)

16 filas · 406577 bytes · `sha256:575a006e13aa1dcb6baf4740b761f888ad28737c5304ccd5d88fb1a485f61898`

Columnas: `estacion_id`, `estacion`, `tipo`, `fecha`, `lon`, `lat`, `acumulado_mm`, `crudo_mm`, `estado`, `observacion`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-informacion-pluviometrica` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.lluvia_montevideo bajar datos/lluvia && python -m uydatos.lluvia_montevideo ahora datos/lluvia/ultimas_24h.csv
```

[Referencia de la API](../referencia.md)

