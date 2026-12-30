# `uydatos.inac_imex_semanal`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INAC, evolución semanal de exportaciones del sector cárnico (XLSX del sitio)
- **Qué trae:** Exportaciones semanales de carne bovina, ovina y otros productos en millones de USD, miles de toneladas peso carcasa y USD/tonelada, desde 2002; es el denominador del RHE

## Trampa principal

Dos cabeceras y tres columnas vacías bajo OTROS PRODUCTOS; semanas sabados corridas (años de 53), la fecha de actualización de la hoja (16/12) es anterior a la última semana (19/12), «Ton PC» está en miles de toneladas y 3 filas traen la ovina vacía (None, no 0).

## Línea de base (informe del 2026-12-14)

1303 filas · 281329 bytes · `sha256:5a546d658041d68ad10f76756fc89d830197ca639964e647cbf23480848ed6e9`

Columnas: `semana`, `bovina_musd`, `bovina_ton_pc`, `bovina_usd_ton_pc`, `bovina_usd_ton_pc_movil_30d`, `ovina_musd`, `ovina_ton_pc`, `ovina_usd_ton_pc`, `ovina_usd_ton_pc_movil_30d`, `otros_musd`, `total_musd`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `—` | INAC | no declara |

- `INAC`: Revisión: 2026-12-24 · [Evidencia](https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac) · Motivo: El punto 4 restringe la redistribución sin permiso previo por escrito. · Términos: «Cualquier distribución, publicación o explotación comercial o promocional del sitio web de INAC, o de cualquiera de sus contenidos, códigos, datos o materiales, está estrictamente prohibida, a menos de que el Usuario haya recibido el previo permiso expreso por escrito de INAC o de algún otro poseedor de derechos aplicable.»

## CLI

```sh
python -m uydatos.inac_imex_semanal bajar datos/imex.xlsx && python -m uydatos.inac_imex_semanal ver datos/imex.xlsx 2026-11-01 2026-12-31
```

[Referencia de la API](../referencia.md)

