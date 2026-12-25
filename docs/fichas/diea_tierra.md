# `uydatos.diea_tierra`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-09
- **Fuente:** MGAP-DIEA, serie «Precio de la tierra» (catálogo de datos abiertos)
- **Qué trae:** Compraventas y arrendamientos de campos de 10 o más hectáreas por departamento y semestre, con monto en USD, superficie y contratos
- **Datasets:** `mgap-serie-precio-de-la-tierra-compraventas`, `mgap-serie-precio-de-la-tierra-arrendamientos`

## Trampa principal

El CSV de compraventas no trae el departamento y parte los decimales (coma); el semestre 999 es sin dato y se suma al año; una fila que falta no es un cero; solo operaciones de 10 o más hectáreas.

## Línea de base (informe del 2026-12-14)

817 filas · 43343 bytes · `sha256:6d4a9aee6b6935b5c9a2279637aa4eaf9283598327f36ae0e34ce94cef6fa935`

Columnas: `depto`, `departamento`, `anio`, `semestre`, `monto_usd`, `hectareas`, `contratos`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `mgap-serie-precio-de-la-tierra-arrendamientos` | MGAP | odc-uy |
| `mgap-serie-precio-de-la-tierra-compraventas` | MGAP | odc-uy |

## CLI

```sh
python -m uydatos.diea_tierra bajar arrendamientos datos/arrendamientos.xlsx && python -m uydatos.diea_tierra resumen arrendamientos datos/arrendamientos.xlsx Soriano
```

[Referencia de la API](../referencia.md)

