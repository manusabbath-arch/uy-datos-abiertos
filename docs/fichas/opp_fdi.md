# `uydatos.opp_fdi`

- **Tipo:** `url`
- **Medido:** 2026-12-14
- **Fuente:** OPP, tablero de ejecución del FDI
- **Qué trae:** Cartera de proyectos del Fondo de Desarrollo del Interior (FDI) por departamento

## Trampa principal

Un departamento o año sin datos devuelve una página válida con todo en 0; un mes que no terminó viene en 0 y no vacío; el financiamiento OPP no es el costo de la obra.

## Línea de base (informe del 2026-12-14)

el tablero del FDI rechaza con 403 Forbidden los pedidos desde servidores fuera de Uruguay (medido el 15/12/2026; ver PR #75): no se puede verificar desde el CI, hace falta una conexión uruguaya

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.opp_fdi bajar datos/opp/fdi.html
```

[Referencia de la API](../referencia.md)

