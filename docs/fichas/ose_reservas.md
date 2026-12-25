# `uydatos.ose_reservas`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-17
- **Fuente:** OSE
- **Qué trae:** Reservas de agua diarias del Sistema Metropolitano (Paso Severino y Canelón Grande)
- **Datasets:** `ose-reservas-de-agua-y-agua-elevada-diaria-sistema-metropolitano`

## Trampa principal

`-1` es sin dato (no cero ni número), Canelón Grande y el total metropolitano no existen antes de 2022 y el nombre del archivo de datos cambió entre el 15 y el 17/12.

## Línea de base (informe del 2026-12-14)

5157 filas · 210245 bytes · `sha256:52cbfcc56171de7071d13d4c7cb8ce2ae3c3339b523d93eb0be578a21a307e45`

Columnas: `fecha`, `nivel_ps_m`, `volumen_ps_m3`, `nivel_cg_m`, `volumen_cg_m3`, `reserva_metropolitana_m3`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `ose-reservas-de-agua-y-agua-elevada-diaria-sistema-metropolitano` | OSE | odc-uy |

## CLI

```sh
python -m uydatos.ose_reservas bajar datos/ose_reservas && python -m uydatos.ose_reservas resumen datos/ose_reservas/datos.csv
```

[Referencia de la API](../referencia.md)

