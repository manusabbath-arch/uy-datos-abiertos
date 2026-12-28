# `uydatos.compras`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-17
- **Fuente:** ARCE (OCDS 1.1)
- **Qué trae:** Adjudicaciones del Estado desde 2002: organismo, ítems, cantidad, precio, unidad, moneda, modalidad; precios de referencia por producto
- **Datasets:** `arce-datos-historicos-de-compras`

## Trampa principal

Un solo ítem es el 77% de lo adjudicado en pesos en 2024 (y otro el 53% en 2025), con cantidad × precio imposible. El total es cantidad × precio; hay llamados y anulaciones mezclados; el ZIP cambia de estructura entre años.

## Línea de base (informe del 2026-12-14)

140144 filas · 27132122 bytes · `sha256:7c0b8ed906118bf2316562702ee9627e7332acdb8853f4b5beee5abf0c302f42`

Columnas: `ocid`, `fecha`, `fecha_adjudicacion`, `comprador`, `proveedor`, `estado`, `modalidad`, `items`, `importes`, `sin_moneda`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `arce-datos-historicos-de-compras` | ARCE | odc-uy |

## CLI

```sh
python -m uydatos.compras bajar 2025 datos/compras2025.zip && python -m uydatos.compras resumen datos/compras2025.zip --formato csv
```

[Referencia de la API](../referencia.md)

