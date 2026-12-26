# `uydatos.ursea`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-17
- **Fuente:** URSEA y ANCAP, catálogo de datos abiertos
- **Qué trae:** Precio de paridad de importación (PPI) de los combustibles, su desglose desde el FOB, y el precio ex planta de ANCAP, comparados mes a mes
- **Datasets:** `ursea-ppi_vs_pe_v2`, `ursea-componentes_del_ppi_de_combustibles`, `ancap-precio-combustible-ex-planta`

## Trampa principal

Se compara sin impuestos contra sin impuestos; el PPI de una ventana rige el mes siguiente; el archivo ex planta de ANCAP es un registro acumulado con tres formatos de fecha y 93 pares contradictorios (todos de gases); una ventana del PPI termina antes de empezar; el recurso «PPI al consumidor final» fue pisado con otro archivo.

## Línea de base (informe del 2026-12-14)

590 filas · 776867 bytes · `sha256:40e0d3cddfac09d1056f22bf200f2e990e7e064d5685f24a80f4bd97ddf8972c`

Columnas: `inicio`, `fin`, `vigencia`, `dias`, `producto`, `sin_impuestos`, `sin_impuestos_con_agro`, `con_impuestos`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `ancap-precio-combustible-ex-planta` | ANCAP | odc-uy |
| `ursea-componentes_del_ppi_de_combustibles` | URSEA | odc-uy |
| `ursea-ppi_vs_pe_v2` | URSEA | odc-uy |

## CLI

```sh
python -m uydatos.ursea comparar datos/ "Gasoil 50-S"
```

[Referencia de la API](../referencia.md)

