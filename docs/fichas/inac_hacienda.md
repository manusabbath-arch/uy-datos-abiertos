# `uydatos.inac_hacienda`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** INAC, serie mensual de precios de hacienda (XLSX del sitio)
- **Qué trae:** Los precios del novillo, la vaca, la vaquillona y los ovinos en USD por kilo, mes por mes desde 1998

## Trampa principal

La columna Fecha no coincide con Año y Mes en 37 de 88 filas, el mes viene como «Set» y «set», la cabecera es de dos filas, y «en pie» y «en 4ta balanza» no son comparables.

## Línea de base (informe del 2026-12-14)

337 filas · 142480 bytes · `sha256:045c1970f5c84945db88dd52b935358fecaddb16903abba5299caca8aab0f7f7`

Columnas: `mes`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `—` | INAC | no declara |

- `INAC`: Revisión: 2026-12-24 · [Evidencia](https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac) · Motivo: El punto 4 restringe la redistribución sin permiso previo por escrito. · Términos: «Cualquier distribución, publicación o explotación comercial o promocional del sitio web de INAC, o de cualquiera de sus contenidos, códigos, datos o materiales, está estrictamente prohibida, a menos de que el Usuario haya recibido el previo permiso expreso por escrito de INAC o de algún otro poseedor de derechos aplicable.»

## CLI

```sh
python -m uydatos.inac_hacienda bajar datos/hacienda.xlsx && python -m uydatos.inac_hacienda ver datos/hacienda.xlsx 2026-01 2026-11
```

[Referencia de la API](../referencia.md)

