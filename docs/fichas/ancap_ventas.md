# `uydatos.ancap_ventas`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-17
- **Fuente:** ANCAP, catálogo de datos abiertos
- **Qué trae:** Cantidad de ventas de combustibles por mercado, producto y mes: el denominador de mercado
- **Datasets:** `ancap-cantidad-ventas-combustibles`

## Trampa principal

La columna Unidad mezcla miles de m³ con toneladas, y el archivo es una ventana móvil de cinco años con huecos en el medio, no sólo al final.

## Línea de base (informe del 2026-12-14)

1223 filas · 73171 bytes · `sha256:a2654fbf667d17cc467b2b790fc63ca5b491f64e3faf15848e3444a2d66f7adc`

Columnas: `mercado`, `anio`, `mes`, `familia`, `linea`, `bandera`, `cantidad`, `unidad`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `ancap-cantidad-ventas-combustibles` | ANCAP | odc-uy |

## CLI

```sh
python -m uydatos.ancap_ventas resumen datos/ancap_ventas.csv
```

[Referencia de la API](../referencia.md)

