# `uydatos.camara_granos`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** Cámara Mercantil de Productos del País, pizarra de cereales y oleaginosas (XLSX del sitio)
- **Qué trae:** Precio por tonelada en US$ de trigo, maíz, sorgo, avena, cebada, girasol, soja, canola y sus derivados, puesto en Montevideo, Nueva Palmira o establecimiento, dos veces por semana

## Trampa principal

La URL cambia dos veces por semana y la página apila todos los años; la fila 2 trae las fechas y la etiqueta del día de la semana miente (2026-02-17 es martes y dice Miércoles); los precios son enteros, rangos «a/b» en texto, «Nominal» o asteriscos de 5 y 6, y un 180190 en U6 no se corrige.

## Línea de base (informe del 2026-12-14)

3230 filas · 49254 bytes · `sha256:3c66c74f33fadf9b70112fc5d776fdbc734c86562f26d98973534d67e86ee5b6`

Columnas: `rubro`, `producto`, `posicion`, `fecha`, `estado`, `precio_usd_t`, `minimo_usd_t`, `maximo_usd_t`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.camara_granos bajar datos/granos.xlsx && python -m uydatos.camara_granos ver datos/granos.xlsx 2026-12-23
```

[Referencia de la API](../referencia.md)

