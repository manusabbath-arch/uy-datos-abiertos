# `uydatos.dgi_vencimientos`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** DGI, calendario general de vencimientos (`gub.uy/direccion-general-impositiva`)
- **Qué trae:** Las fechas de cada obligación del año (CEDE, NO CEDE y por impuesto) con la resolución de cada prórroga

## Trampa principal

Las celdas dicen «22» y el mes está en la columna; el `data-title` de CEDE y NO CEDE está corrido una columna; el asterisco es una prórroga con su resolución y se reinicia en cada ordinal; la página no trae fecha de actualización.

## Línea de base (informe del 2026-12-14)

28 filas · 70739 bytes · `sha256:4224861fb64412829389c75992556129df6d913019a3c352a1b3c1cb777d1cc6`

Columnas: `ordinal`, `titulo`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.dgi_vencimientos bajar datos/vencimientos.html && python -m uydatos.dgi_vencimientos ver datos/vencimientos.html 3
```

[Referencia de la API](../referencia.md)

