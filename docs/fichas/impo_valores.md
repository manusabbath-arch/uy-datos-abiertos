# `uydatos.impo_valores`

- **Tipo:** `url`
- **Medido:** 2026-12-09
- **Fuente:** IMPO, `impo.com.uy/valores`
- **Qué trae:** La UR, la URA y el CRA mes por mes desde 1974, con sus decretos

## Trampa principal

El HTML deja celdas sin cerrar (correrían las columnas), la página es iso-8859-1, hay 9 celdas con typos, los valores anteriores a 1993 están en N$ y el CRA no siempre es el cociente del IPC (sí desde 2023-02).

## Línea de base (informe del 2026-12-14)

628 filas · 263958 bytes · `sha256:635955fbe02d59cfaf93e7ce6906b50e11e3487f0bd06d93a72b32432a16b534`

Columnas: `mes`, `ur`, `ur_moneda`, `ura`, `ura_moneda`, `cra_industria_comercio`, `cra_casa_habitacion`, `decreto_ur`, `decreto_ura`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.impo_valores bajar datos/valores.html && python -m uydatos.impo_valores ver datos/valores.html 2026
```

[Referencia de la API](../referencia.md)

