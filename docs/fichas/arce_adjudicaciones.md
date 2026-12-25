# `uydatos.arce_adjudicaciones`

- **Tipo:** `url`
- **Medido:** 2026-12-14
- **Fuente:** ARCE, RSS y página de detalle
- **Qué trae:** Adjudicaciones de compras del Estado del año en curso

## Trampa principal

El RSS corta en 1.000 publicaciones sin avisar (sin inciso son cuatro días); el monto puede ser una tarifa (1,00 HORA) y no el contrato; un proveedor extranjero no trae RUT.

## Línea de base (informe del 2026-12-14)

20 filas · 18703 bytes · `sha256:8327be277f1465369f431221c3c146274ba86cadd9f19e2f36a8d4c652b00c09`

Columnas: `id`, `procedimiento`, `organismo`, `unidad`, `objeto`, `publicado`, `url`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.arce_adjudicaciones ver datos/arce_adjudicaciones.json
```

[Referencia de la API](../referencia.md)

