# `uydatos.feriados`

- **Tipo:** `offline`
- **Medido:** 2026-11-27
- **Fuente:** Offline (leyes en IMPO)
- **Qué trae:** Feriados nacionales (pagos, laborables, trasladados) y días hábiles

## Trampa principal

El 19/4, el 18/5 y el 12/10 se observan el lunes más cercano (Ley 16.805): el 18/05/2027 es martes y el feriado es el lunes 17. Dos feriados pueden caer el mismo día.

## Línea de base (informe del 2026-12-14)

no lee una fuente: calcula los feriados desde las leyes

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

No tiene CLI: es un módulo de biblioteca (`python -m uydatos` no lo lista).

[Referencia de la API](../referencia.md)

