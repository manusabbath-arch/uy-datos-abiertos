# `uydatos.ose_metropolitano`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-28
- **Fuente:** OSE
- **Qué trae:** Conductividad medida, y cloruros y sodio estimados, del agua del Sistema Metropolitano, por día desde 2023
- **Datasets:** `ose-cloruros-y-sodio-en-agua-potable-sistema-metropolitano`

## Trampa principal

La conductividad se mide; los cloruros y el sodio se estiman con ella. Hay sodios negativos publicados, y entre enero y abril de 2026 las estimaciones no salen de la fórmula de la ficha.

## Línea de base (informe del 2026-12-14)

1437 filas · 61876 bytes · `sha256:8a32b58ab4b034998499f5f059380627e8acd2405adfb841804f825d44e31679`

Columnas: `fecha`, `conductividad_medida_4lb`, `conductividad_medida_5lb`, `conductividad_medida_6lb`, `cloruros_estimados_4lb`, `sodio_estimado_4lb`, `cloruros_estimados_5lb`, `sodio_estimado_5lb`, `cloruros_estimados_6lb`, `sodio_estimado_6lb`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `ose-cloruros-y-sodio-en-agua-potable-sistema-metropolitano` | OSE | odc-uy |

## CLI

```sh
python -m uydatos.ose_metropolitano bajar datos/ose_metropolitano.csv && python -m uydatos.ose_metropolitano ultimo datos/ose_metropolitano.csv
```

[Referencia de la API](../referencia.md)

