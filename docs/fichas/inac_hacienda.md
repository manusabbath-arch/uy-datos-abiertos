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

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.inac_hacienda bajar datos/hacienda.xlsx && python -m uydatos.inac_hacienda ver datos/hacienda.xlsx 2026-01 2026-11
```

[Referencia de la API](../referencia.md)

