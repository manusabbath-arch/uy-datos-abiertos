# `uydatos.rut`

- **Tipo:** `offline`
- **Medido:** 2026-10-17
- **Fuente:** Offline
- **Qué trae:** Dígito verificador de RUT y cédula

## Trampa principal

Excel convierte el RUT en float y se come el cero inicial.

## Línea de base (informe del 2026-12-14)

no lee una fuente: calcula el dígito verificador

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

No tiene CLI: es un módulo de biblioteca (`python -m uydatos` no lo lista).

[Referencia de la API](../referencia.md)

