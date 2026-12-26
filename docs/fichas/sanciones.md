# `uydatos.sanciones`

- **Tipo:** `catalogo`
- **Medido:** 2026-11-27
- **Fuente:** Defensa del Consumidor (SIPC), catálogo de datos abiertos
- **Qué trae:** Sanciones aplicadas a empresas por Defensa del Consumidor
- **Datasets:** `defensa-del-consumidor-sanciones-a-empresas`

## Trampa principal

El nombre del recurso no es el nombre del archivo y el `rut` viene con relleno. Desde 2026-11, 1.738 de 1.835 RUT vienen en notación científica (Excel perdió dígitos) y los apercibimientos de 2025 traen el monto vacío.

## Línea de base (informe del 2026-12-14)

1835 filas · 191915 bytes · `sha256:2389481356510dbfa2115bf33312e286349eeae4527500fdcc2e25b6a066eb26`

Columnas: `razon_social`, `nombre_comercial`, `rut`, `rut_crudo`, `departamento`, `fecha`, `motivo`, `tipo`, `monto_ur`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `defensa-del-consumidor-sanciones-a-empresas` | Defensa del Consumidor | odc-uy |

## CLI

```sh
python -m uydatos.sanciones bajar datos/sanciones.csv
```

[Referencia de la API](../referencia.md)

