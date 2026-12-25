# `uydatos.ursea_sanciones`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-25
- **Fuente:** URSEA, catálogo de datos abiertos
- **Qué trae:** Sanciones aplicadas por URSEA a empresas reguladas de combustibles, electricidad, generadores de vapor, eficiencia energética y agua y saneamiento
- **Datasets:** `ursea-ursea_basesanciones2019`

## Trampa principal

El archivo dice marzo-2025 pero el recurso se actualiza en el lugar (se elige el único CSV del dataset); dos encabezados traen espacio final, 4 fechas vienen ilegibles (`None` con el crudo aparte), `Moneda` mezcla `Unidades Idexadas`, `-` y vacíos, y hay 9 filas duplicadas.

## Línea de base (informe del 2026-12-14)

2685 filas · 285680 bytes · `sha256:301de4b0c3dd50786e4c9e84452232b7c5251ea892155ca2f15132bd92e2822f`

Columnas: `fecha`, `fecha_cruda`, `empresa`, `resolucion`, `sancion`, `sancion_cruda`, `importe`, `moneda`, `moneda_cruda`, `sector`, `sector_crudo`, `motivo`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `ursea-ursea_basesanciones2019` | URSEA | odc-uy |

## CLI

```sh
python -m uydatos.ursea_sanciones bajar datos/ursea_sanciones.csv
```

[Referencia de la API](../referencia.md)

