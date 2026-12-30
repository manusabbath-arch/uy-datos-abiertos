# `uydatos.inac_novillo_tipo_2`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INAC, serie mensual del Novillo Tipo 2.0 (XLS del sitio)
- **Qué trae:** El Valor Novillo Tipo 2.0, el valor de la hacienda y el valor agregado industrial en USD por cabeza, mes por mes desde 2022-01

## Trampa principal

Es un .xls con fechas seriales de Excel y cabecera de ocho filas; el total no cierra al centavo con las dos partes en 3 de 58 meses y el XLS llega un mes antes que el PDF (2026-10 contra 2026-11); los términos de INAC restringen redistribuir, así que la copia es local.

## Línea de base (informe del 2026-12-14)

58 filas · 83456 bytes · `sha256:7edee755f6fe4cb5eac7b2b2beab22f71a873b5f1a0370f872d27bc9a1a716fa`

Columnas: `mes`, `valor_novillo_tipo`, `valor_hacienda`, `valor_agregado_industrial`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `—` | INAC | no declara |

- `INAC`: Revisión: 2026-12-24 · [Evidencia](https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac) · Motivo: El punto 4 restringe la redistribución sin permiso previo por escrito. · Términos: «Cualquier distribución, publicación o explotación comercial o promocional del sitio web de INAC, o de cualquiera de sus contenidos, códigos, datos o materiales, está estrictamente prohibida, a menos de que el Usuario haya recibido el previo permiso expreso por escrito de INAC o de algún otro poseedor de derechos aplicable.»

## CLI

```sh
python -m uydatos.inac_novillo_tipo_2 bajar datos/novillo_tipo_2.xls && python -m uydatos.inac_novillo_tipo_2 ver datos/novillo_tipo_2.xls 2022-01 2026-10
```

[Referencia de la API](../referencia.md)

