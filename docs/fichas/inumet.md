# `uydatos.inumet`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-17
- **Fuente:** INUMET, red nacional
- **Qué trae:** Observaciones horarias de temperatura, lluvia, humedad, viento y presión en siete estaciones del país
- **Datasets:** `inumet-observaciones-meteorologicas-temperatura-del-aire-en-el-uruguay`, `inumet-observaciones-meteorologicas-precipitacion-puntual-en-el-uruguay`, `inumet-observaciones-meteorologicas-humedad-relativa-en-el-uruguay`, `inumet-observaciones-meteorologicas-direccion-e-intensidad-del-viento-en-el-uruguay`, `inumet-observaciones-meteorologicas-presion-atmosferica-en-el-uruguay`, `inumet-observaciones-meteorologicas-insolacion-total-en-el-uruguay`

## Trampa principal

La columna estacion_id trae el nombre y puede traer el texto de un error del servidor; la hora es UTC, no local.

## Línea de base (informe del 2026-12-14)

402948 filas · 14629969 bytes · `sha256:9905595c5a566f454e0f408e666593ddb1dbdab5873fc9f35073a81f7766e54a`

Columnas: `fecha`, `estacion`, `temp_aire`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `inumet-observaciones-meteorologicas-direccion-e-intensidad-del-viento-en-el-uruguay` | INUMET | odc-uy |
| `inumet-observaciones-meteorologicas-humedad-relativa-en-el-uruguay` | INUMET | odc-uy |
| `inumet-observaciones-meteorologicas-insolacion-total-en-el-uruguay` | INUMET | odc-uy |
| `inumet-observaciones-meteorologicas-precipitacion-puntual-en-el-uruguay` | INUMET | odc-uy |
| `inumet-observaciones-meteorologicas-presion-atmosferica-en-el-uruguay` | INUMET | odc-uy |
| `inumet-observaciones-meteorologicas-temperatura-del-aire-en-el-uruguay` | INUMET | odc-uy |

## CLI

```sh
python -m uydatos.inumet bajar precipitacion datos/inumet_precip.csv
```

[Referencia de la API](../referencia.md)

