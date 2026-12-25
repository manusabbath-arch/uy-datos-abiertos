# `uydatos.hojas`

- **Tipo:** `archivo`
- **Medido:** 2026-10-17
- **Fuente:** El archivo que le des (opcional: `openpyxl` y `xlrd`)
- **Qué trae:** Las filas de una hoja de cálculo XLSX o XLS, con los valores ya tipados

## Trampa principal

El formato que declara el catálogo miente: 23 de 24 recursos «XLS» son XLSX. El motor sale de la firma del archivo, no del metadato.

## Línea de base (informe del 2026-12-14)

necesita un archivo de planilla

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.hojas ver datos/hoja.xlsx
```

[Referencia de la API](../referencia.md)

