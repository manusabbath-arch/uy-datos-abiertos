# `uydatos.miem_electricidad`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-20
- **Fuente:** MIEM, Dirección Nacional de Energía (catálogo)
- **Qué trae:** Generación de electricidad por fuente y por año desde 1965, en GWh: fósil, biomasa, hidráulica, eólica, solar y total
- **Datasets:** `miem-generacion-de-electricidad-por-fuente`

## Trampa principal

El CSV está en latin-1 (`AÑO`), las celdas vacías de biomasa, eólica y solar son `None` y no cero, y XLSX, CSV y XML comparten el nombre del recurso.

## Línea de base (informe del 2026-12-14)

61 filas · 2581 bytes · `sha256:a56aebaef96b15cb76641a717130ec1f514d0fac9d172217ec9ee53506950130`

Columnas: `anio`, `fosil_gwh`, `biomasa_gwh`, `hidraulica_gwh`, `eolica_gwh`, `solar_gwh`, `total_gwh`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `miem-generacion-de-electricidad-por-fuente` | Ministerio de Industria, Energía y Minería | odc-uy |

## CLI

```sh
python -m uydatos.miem_electricidad bajar datos/miem && python -m uydatos.miem_electricidad resumen datos/miem/miem_electricidad.csv 2020 2025
```

[Referencia de la API](../referencia.md)

