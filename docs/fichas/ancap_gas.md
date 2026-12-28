# `uydatos.ancap_gas`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-28
- **Fuente:** ANCAP, catálogo de datos abiertos
- **Qué trae:** Ventas mensuales de gas natural por zona geográfica (LITORAL y SUR) en m³: transporte firme, transporte interrumpible y gas consumido
- **Datasets:** `ancap-ventas-gas-natural-por-zona`

## Trampa principal

Dos filas (2023-02 y 2023-03, LITORAL) vienen con 5 campos: falta TransporteInterrumpible y el 5.º es GasConsumido (se lee como None); un "0" en TransporteInterrumpible es un cero real.

## Línea de base (informe del 2026-12-14)

186 filas · 8745 bytes · `sha256:1a40253b23891528b6283a087ae998e41ea3f4caa16f9d0a101b837e5ddcbf20`

Columnas: `anio`, `mes`, `zona`, `transporte_firme_m3`, `transporte_interrumpible_m3`, `gas_consumido_m3`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `ancap-ventas-gas-natural-por-zona` | ANCAP | odc-uy |

## CLI

```sh
python -m uydatos.ancap_gas bajar datos/ancap_gas.csv
```

[Referencia de la API](../referencia.md)

