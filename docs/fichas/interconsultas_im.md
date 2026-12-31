# `uydatos.interconsultas_im`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-31
- **Fuente:** Intendencia de Montevideo, División Salud
- **Qué trae:** Interconsultas del primer nivel por policlínica y mes, desde 2022: asistidas, derivadas, resueltas y el porcentaje de resolutividad
- **Datasets:** `intendencia-montevideo-interconsultas`

## Trampa principal

2023-03-01, Jose P. Varela: resueltas=-4 con asistidas=9 (la suma cierra y la fila se conserva marcada). El nombre del recurso es 'Interconsultas - AAAA', no el del archivo.

## Línea de base (informe del 2026-12-14)

No figura en `docs/fuentes.json`.

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.interconsultas_im bajar datos/interconsultas && python -m uydatos.interconsultas_im resumen datos/interconsultas/interconsultas_2026.csv
```

[Referencia de la API](../referencia.md)

