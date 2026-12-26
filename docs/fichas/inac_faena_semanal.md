# `uydatos.inac_faena_semanal`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INAC, faena semanal por especie (XLSX del sitio)
- **Qué trae:** Cabezas faenadas por semana en establecimientos habilitados: bovinos (novillos, vacas, vaquillonas, terneros, toros) y ovinos (borregos, capones, carneros, corderos, ovejas), desde 2005

## Trampa principal

Dos hojas (Bovinos y Ovinos, sin porcinos) y 26 columnas de las que solo 8 tienen datos; 5 filas con fechas incoherentes (una termina el 02/01/2015), 4 celdas con media cabeza, 32 vacíos en Ovinos y 4 totales de Bovinos que no suman sus categorías.

## Línea de base (informe del 2026-12-14)

1146 filas · 300663 bytes · `sha256:d936d2a37646b0accb7416117c18660f37f0143b6c4ec369d7a69f4c6b0d2fdd`

Columnas: `semana`, `inicio`, `bovinos`, `ovinos`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `—` | Instituto Nacional de Carnes (INAC) | no declara |

## CLI

```sh
python -m uydatos.inac_faena_semanal bajar datos/faena_semanal.xlsx && python -m uydatos.inac_faena_semanal ver datos/faena_semanal.xlsx 2026-12-06 2026-12-19
```

[Referencia de la API](../referencia.md)

