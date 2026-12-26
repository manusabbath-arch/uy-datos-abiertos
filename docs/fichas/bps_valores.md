# `uydatos.bps_valores`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** BPS, valores históricos (`bps.gub.uy`)
- **Qué trae:** El salario mínimo nacional, la BPC, la BFC y la UR mes por mes desde 1992

## Trampa principal

Un año sin datos devuelve la tabla actual sin error (el salario mínimo de 1991 sería el de 2026), el servidor responde gzip sin que se lo pidan, antes de 1993 los valores están en N$ y la UR del BPS difiere de la de IMPO en 8 meses.

## Línea de base (informe del 2026-12-14)

59 filas · 1432 bytes · `sha256:39dc57525c702a28480a036cfe2f988c1bd796f4e6ccd1ebd9de80cb265b7e68`

Columnas: `vigencia`, `valor`, `moneda`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.bps_valores bajar 21 datos/salario_minimo.html && python -m uydatos.bps_valores ver 21 datos/salario_minimo.html
```

[Referencia de la API](../referencia.md)

