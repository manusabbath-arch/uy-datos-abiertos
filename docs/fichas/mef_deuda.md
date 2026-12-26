# `uydatos.mef_deuda`

- **Tipo:** `url`
- **Medido:** 2026-12-23
- **Fuente:** MEF, Unidad de Gestión de Deuda (sitio de la UGD)
- **Qué trae:** Deuda bruta, activos financieros (liquidez de tesorería y otros activos) y deuda neta del Gobierno Central, por período, en millones de USD, miles de millones de UYU y % del PIB

## Trampa principal

El nombre del XLSX cambia cada trimestre y se resuelve en la página de la UGD; las etiquetas están en la columna B con espacios iniciales y el último período del bloque % de PIB trae « (*)».

## Línea de base (informe del 2026-12-14)

195 filas · 24005 bytes · `sha256:9fef6472aa292854c31d11d28eeba9100352b0f09eb021734a7278a3c8203eb0`

Columnas: `periodo`, `unidad`, `indicador`, `valor`, `preliminar`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.mef_deuda bajar datos/deuda.xlsx && python -m uydatos.mef_deuda resumen datos/deuda.xlsx
```

[Referencia de la API](../referencia.md)

