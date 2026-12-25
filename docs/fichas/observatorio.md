# `uydatos.observatorio`

- **Tipo:** `url`
- **Medido:** 2026-10-17
- **Fuente:** MIDES, Observatorio Social en gub.uy
- **Qué trae:** Los 1.264 indicadores sociales vivos (pobreza, empleo, educación, vivienda...), con su ficha: unidad, fuente y forma de cálculo

## Trampa principal

La copia del catálogo quedó en 2019; la página viva llega a 2024. Dos formatos de número (las páginas viejas usan punto decimal y se rechazan), `-` y `.` son «sin dato», las filas «Total» van mezcladas y los mapas por departamento muestran un solo año.

## Línea de base (informe del 2026-12-14)

necesita un slug de indicador

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.observatorio buscar pobreza
```

[Referencia de la API](../referencia.md)

