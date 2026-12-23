# Generación de electricidad por fuente del BEN (MIEM): medición (2026-12-20)

Lector: `uydatos.miem_electricidad`. Dataset `miem-generacion-de-electricidad-por-fuente` (BEN - Generación de
electricidad por fuente). El detalle de cada hallazgo está en el docstring del módulo; acá queda lo medido.

## Archivo

Recurso CSV «Generación de electricidad por fuente»: 2.581 bytes (el catálogo declara lo mismo), sha256
`a56aebaef96b15cb76641a717130ec1f514d0fac9d172217ec9ee53506950130`, 62 líneas (1 encabezado + 61 filas),
latin-1, CRLF, delimitador `;`, punto decimal. Recurso modificado el 2026-07-31; paquete, el 2026-11-16.

- 61 años consecutivos, 1965 a 2025, sin duplicados.
- Vacíos: `EE_B` 35 (arranca en 2000), `EE_Eo` 43 (2008), `EE_S` 49 (2014). `EE_F`, `EE_H` y `TOTAL` completos.
- Extremos: fósil 6,604 a 3.748,241 GWh; hidráulica 610,465 a 9.649,13; total 1.715,116 a 17.204,27.
- `TOTAL` coincide con la suma de las fuentes con dato en las 61 filas.
- 2023 (año seco): hidráulica 3.516,321 y fósil 1.020,6; 2024: hidráulica 7.331,382 y fósil 184,684.

## Trampas

- **Latin-1**: la `Ñ` de `AÑO` es el byte `D1` (`41 D1 4F`), inválido en UTF-8.
- **Vacío es `None`, no cero** (lo dice el metadato JSON): 35/43/49 celdas en biomasa/eólica/solar.
- **Los tres recursos de datos se llaman igual** (XLSX, CSV y XML): se elige por nombre y formato CSV.
- El metadato JSON declara la unidad GWh de cada columna.

## Verificación

- Tests sin red y 1 `red` contra el catálogo real.
