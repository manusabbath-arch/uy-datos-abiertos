# `uydatos.efluentes_im`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo, SECCA
- **Qué trae:** Monitoreo de efluentes industriales de Montevideo
- **Datasets:** `intendencia-montevideo-monitoreo-de-efluentes-industriales1`

## Trampa principal

Un número es a veces el límite de detección y un 0 en un metal es «no detectable» (lo dice el metadato), el esquema cambió 12 veces y hay archivos en cp1252, en UTF-8 y con texto roto en la fuente.

## Línea de base (informe del 2026-12-14)

33 filas · 9689 bytes · `sha256:897254afe8eaa67afe74f6ae5c8d3aacd607d39050a0ae2e154ac3f5f943db8e`

Columnas: `numero_empresa`, `empresa`, `fecha`, `hora`, `hora_texto`, `acta`, `motivo`, `motivo_clave`, `tipo_muestra`, `contramuestra`, `punto`, `columna_sin_nombre`, `ph_in_situ`, `temperatura_c`, `ph`, `dbo5_mg_l`, `dqo_mg_l`, `grasas_aceites_mg_l`, `sulfuros_mg_l`, `ss1h_ml_l`, `sst_mg_l`, `solidos_totales_mg_l`, `amonio_mg_l`, `fosforo_mg_l`, `coliformes_fecales_ufc_100ml`, `cr_mg_l`, `pb_mg_l`, `cd_mg_l`, `cu_mg_l`, `zn_mg_l`, `censura`, `textos`, `imposibles`, `cuenca`, `vertido`, `ramo`, `subramo`, `padron`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-monitoreo-de-efluentes-industriales1` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.efluentes_im bajar datos/efluentes 2026-01 2026-11 && python -m uydatos.efluentes_im resumen datos/efluentes/efluentes_2026-11.csv
```

[Referencia de la API](../referencia.md)

