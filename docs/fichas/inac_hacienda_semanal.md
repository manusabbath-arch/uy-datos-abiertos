# `uydatos.inac_hacienda_semanal`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INAC, serie semanal de precios de hacienda (XLSX del sitio)
- **Qué trae:** Los precios semanales del novillo, la vaca, la vaquillona, el cordero y la oveja en USD por kilo, desde 2000; «en pie», «en predressing», «en 4ta balanza» y «en gancho»

## Trampa principal

Cinco hojas con tres layouts y hasta 16.384 columnas declaradas; una fecha en texto (31/02/2021) en NOVILLO se saltea y se cuenta; Sem_Fin no siempre son seis días; Año/Mes/Sem están a medio llenar; «en pie» y «en 4ta balanza» no son comparables.

## Línea de base (informe del 2026-12-14)

5788 filas · 1151501 bytes · `sha256:f355b2f1387ba0dba3283fdd1a095b0cef63a05afd73197eebbc82854006dfaf`

Columnas: `producto`, `semana_inicio`, `semana_fin`, `en_pie_usd_kg`, `en_predressing_usd_kg`, `en_4ta_balanza_usd_kg`, `en_gancho_usd_kg`, `corriente_a_campo_usd_kg`, `corriente_puesto_usd_kg`, `corriente_a_levantar_usd_kg`, `corriente_campo_a_levantar_usd_kg`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `—` | INAC | no declara |

- `INAC`: Revisión: 2026-12-24 · [Evidencia](https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac) · Motivo: El punto 4 restringe la redistribución sin permiso previo por escrito. · Términos: «Cualquier distribución, publicación o explotación comercial o promocional del sitio web de INAC, o de cualquiera de sus contenidos, códigos, datos o materiales, está estrictamente prohibida, a menos de que el Usuario haya recibido el previo permiso expreso por escrito de INAC o de algún otro poseedor de derechos aplicable.»

## CLI

```sh
python -m uydatos.inac_hacienda_semanal bajar datos/hacienda_semanal.xlsx && python -m uydatos.inac_hacienda_semanal ver datos/hacienda_semanal.xlsx 2026-11-01 2026-12-13
```

[Referencia de la API](../referencia.md)

