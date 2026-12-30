# `uydatos.inac_rhe`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INAC, Relación Hacienda/Exportación semanal (XLSX del sitio)
- **Qué trae:** El RHE de novillo y vaca (promedio móvil de 3 semanas de hacienda en 4ta balanza sobre el ingreso de exportación, en USD/kg canal), semana a semana desde 2005

## Trampa principal

La URL fechada serie-rhe-DD-MM-AAAA.xlsx cambia cada semana (la fecha del nombre es el fin de semana, no el inicio); dos filas de cabecera con celdas combinadas; el RHE es promedio móvil de 3 semanas, no el ACG spot ni el inac_hacienda mensual.

## Línea de base (informe del 2026-12-14)

1145 filas · 119449 bytes · `sha256:04a1debd468089fa804f7c4af199a0ea44877a0b662720f5413aef01683d6702`

Columnas: `semana_inicio`, `semana_fin`, `ingreso_exportacion_usd_kg`, `precio_novillo_usd_kg`, `precio_vaca_usd_kg`, `rhe_novillo`, `rhe_vaca`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `—` | INAC | no declara |

- `INAC`: Revisión: 2026-12-24 · [Evidencia](https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac) · Motivo: El punto 4 restringe la redistribución sin permiso previo por escrito. · Términos: «Cualquier distribución, publicación o explotación comercial o promocional del sitio web de INAC, o de cualquiera de sus contenidos, códigos, datos o materiales, está estrictamente prohibida, a menos de que el Usuario haya recibido el previo permiso expreso por escrito de INAC o de algún otro poseedor de derechos aplicable.»

## CLI

```sh
python -m uydatos.inac_rhe bajar datos/rhe.xlsx && python -m uydatos.inac_rhe ver datos/rhe.xlsx 2026-11-01 2026-12-12
```

[Referencia de la API](../referencia.md)

