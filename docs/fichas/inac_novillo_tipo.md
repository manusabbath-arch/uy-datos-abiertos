# `uydatos.inac_novillo_tipo`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** INAC, serie mensual del Novillo Tipo 2007-2021 (XLS del sitio)
- **Qué trae:** El Valor Novillo Tipo, el valor de la hacienda y el valor agregado industrial en USD por cabeza, mes por mes de 2007 a 2021

## Trampa principal

Es un .xls con fechas seriales de Excel, cabecera de ocho filas y el total no siempre suma las dos partes (±1 USD en 22 de 180 meses); la serie tabular termina en 2021.

## Línea de base (informe del 2026-12-14)

180 filas · 90112 bytes · `sha256:0dec4e4240769c593f38fab34353e1c92843a21ebc6c6b4bc9327bbdcbf9471c`

Columnas: `mes`, `valor_novillo_tipo`, `valor_hacienda`, `valor_agregado_industrial`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.inac_novillo_tipo bajar datos/novillo_tipo.xls && python -m uydatos.inac_novillo_tipo ver datos/novillo_tipo.xls 2007-01 2021-12
```

[Referencia de la API](../referencia.md)

