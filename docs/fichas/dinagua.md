# `uydatos.dinagua`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** DINAGUA, Observatorio Hidrológico (`ambiente.gub.uy/dinagua-obh/api`)
- **Qué trae:** Nivel y caudal de 106 estaciones de los ríos del país (Negro, Santa Lucía, Cuareim, Yí, Laguna Merín...) de seis proveedores, y las reservas de OSE; unos 6 días

## Trampa principal

Cada estación llega partida en trozos de un día que se repiten (3 de 803 lecturas con valor distinto), el -999.0 es sin dato, y la altura no es comparable entre estaciones: el cero cambia.

## Línea de base (informe del 2026-12-14)

109 filas · 4570243 bytes · `sha256:ea79780b8dd7255dd3385301af1577434397da96b02c14e2ac32bd4aadd988b1`

Columnas: `nombre`, `proveedor`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.dinagua bajar datos/dinagua && python -m uydatos.dinagua resumen datos/dinagua/datos.json "santa lucia"
```

[Referencia de la API](../referencia.md)

