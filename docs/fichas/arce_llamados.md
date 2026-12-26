# `uydatos.arce_llamados`

- **Tipo:** `url`
- **Medido:** 2026-12-13
- **Fuente:** ARCE, RSS de compras estatales
- **Qué trae:** Los llamados vigentes con su plazo, el que cierra primero adelante, de todo el Estado o de un inciso

## Trampa principal

El plazo no es un campo del RSS: va escrito en `description` con entidades HTML; un organismo inexistente contesta un RSS válido y vacío.

## Línea de base (informe del 2026-12-14)

634 filas · 600825 bytes · `sha256:32d6731bce5d5d6cc10dd1dc762b5f27b7b86f62742349ed091f5d8663e76d8c`

Columnas: `id`, `titulo`, `organismo`, `unidad`, `objeto`, `cierra`, `publicado`, `modificado`, `url`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.arce_llamados bajar datos/llamados.xml && python -m uydatos.arce_llamados ver datos/llamados.xml
```

[Referencia de la API](../referencia.md)

