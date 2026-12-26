# `uydatos.bcu`

- **Tipo:** `url`
- **Medido:** 2026-10-17
- **Fuente:** Banco Central del Uruguay (web service SOAP)
- **Qué trae:** Dólar, Unidad Indexada, peso argentino, real

## Trampa principal

Una respuesta de error se guarda igual y parece un mes sin cotización.

## Línea de base (informe del 2026-12-14)

30 filas · 11522 bytes · `sha256:b03c29ed74e3ce2603d587960ac0772867be7b6a4f424a5653cd513b2b59a218`

Columnas: `fecha`, `valor`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.bcu bajar datos/bcu 2225 2026-01 2026-09
```

[Referencia de la API](../referencia.md)

