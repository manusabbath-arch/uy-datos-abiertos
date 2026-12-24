# `uydatos.diea_anuario_existencias`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** MGAP-DIEA, Anuario Estadístico Agropecuario 2026, Cuadro 10 (XLSX del Centro de Descargas)
- **Qué trae:** Existencias de vacunos y ovinos por año agrícola y departamento, en miles de cabezas, al 30 de junio (2018–2025)

## Trampa principal

El XLSX está formateado para imprimir (título combinado, cabecera con la columna A vacía, bloques vacunos y ovinos con los departamentos en orden distinto); es al 30 de junio; los totales de 2018 no suman los departamentos por 1; los valores están en miles de cabezas; la ficha no declara licencia.

## Línea de base (informe del 2026-12-14)

304 filas · 22650 bytes · `sha256:1e60c62c6e886df51237f88dc7e0ebd20fe1dc7431ea5cdb158a9fe349e9dda3`

Columnas: `anio`, `especie`, `departamento`, `miles_cabezas`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `—` | MGAP | no declara |

## CLI

```sh
python -m uydatos.diea_anuario_existencias bajar datos/existencias.xlsx && python -m uydatos.diea_anuario_existencias ver datos/existencias.xlsx 2025 Tacuarembó
```

[Referencia de la API](../referencia.md)

