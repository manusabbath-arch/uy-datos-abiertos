# `uydatos.dgi_tasas`

- **Tipo:** `url`
- **Medido:** 2026-12-13
- **Fuente:** DGI, tasas de interés mensuales (`gub.uy/direccion-general-impositiva`)
- **Qué trae:** Mora (Art. 94), facilidades (Art. 33) y reducida, mes a mes del año en curso

## Trampa principal

La tabla HTML trae el año en curso completo (diciembre incluido por adelantado), el período sale de la vigencia «01 al 31.01.2026» y el valor es un porcentaje mensual con coma; la historia solo está en los .ods y no se lee.

## Línea de base (informe del 2026-12-14)

12 filas · 40798 bytes · `sha256:6d7b79a5b6822efff7c8b4b14daaf57a948e0d1d4208a0e7a8bc8eb253d5863f`

Columnas: `periodo`, `tasa`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.dgi_tasas bajar datos/mora.html mora && python -m uydatos.dgi_tasas leer datos/mora.html mora
```

[Referencia de la API](../referencia.md)

