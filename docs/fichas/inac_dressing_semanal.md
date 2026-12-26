# `uydatos.inac_dressing_semanal`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INAC, serie semanal de pesos, rendimiento y dressing (XLSX del sitio)
- **Qué trae:** Peso promedio, rendimiento en 3ra y 4ta, y la brecha de dressing por semana, categoría (novillos, vacas) y establecimiento, desde 2013-09

## Trampa principal

La hoja Grafico es un pivote truncado solo de Novillos; Dressing = R4/R3 - 1 (negativo) y no el %; Semana, Año, Trimestre y Mes no coinciden con la fecha; «TOTAL» y «Total», filas duplicadas y rendimientos con valores de peso.

## Línea de base (informe del 2026-12-14)

32024 filas · 3449100 bytes · `sha256:85ae5002c5bb9bd638bc52ca43fe633e501c8612e56e84fb8cc561d016ef5bc6`

Columnas: `semana`, `categoria`, `establecimiento`, `cabezas`, `peso_en_pie`, `peso_en_3ra`, `peso_en_4ta`, `rendimiento_3ra`, `rendimiento_4ta`, `dressing`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `—` | Instituto Nacional de Carnes (INAC) | no declara |

## CLI

```sh
python -m uydatos.inac_dressing_semanal bajar datos/dressing.xlsx && python -m uydatos.inac_dressing_semanal ver datos/dressing.xlsx 2026-10-31 2026-12-05
```

[Referencia de la API](../referencia.md)

