# `uydatos.ina`

- **Tipo:** `url`
- **Medido:** 2026-10-27
- **Fuente:** INA (Argentina), sistema de alerta del INFORM (`alerta.ina.gob.ar`)
- **Qué trae:** Nivel y caudal del río Uruguay en las escalas de Prefectura (Salto Grande Arriba/Abajo y Concordia, desde 1931), con fecha de carga

## Trampa principal

El id es de serie, no de estación: la estación 283 «CONCORDIA (DNCPVN-61…)» es de Brasil, el API responde 200 con cuerpo vacío a series y rangos sin datos, no declara la unidad, el caudal de Concordia (928) trae 3,5 meses de atraso y la cadena de cache sirve versiones viejas a la primera consulta del día.

## Línea de base (informe del 2026-12-14)

32 filas · 4297 bytes · `sha256:2867e2105431b397cb324bf7be5df49e80399efcb5d4b18d9e958daf86868f81`

Columnas: `id`, `serie_id`, `var`, `unidad`, `instancia`, `dia_local`, `valor`, `carga`, `nombre_fuente`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ina resumen datos/ina
```

[Referencia de la API](../referencia.md)

