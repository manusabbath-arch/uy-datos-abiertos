# `uydatos.elecciones`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-17
- **Fuente:** Corte Electoral
- **Qué trae:** Resultados por mesa (totales, votos por partido, plan circuital) de las nacionales 2024, el balotaje 2024 y las departamentales 2025, y las Elecciones BPS 2026 por orden y hoja
- **Datasets:** `corte-electoral-elecciones-nacionales-2024`, `corte-electoral-balotaje_2024`, `corte-electoral-elecciones_departamentales_y_municipales_2025`, `corte-electoral-elecciones-bps-2026`

## Trampa principal

Los observados no están en cada mesa: se escrutan en mesas especiales sin habilitados ni localidad. Sumar todo da el definitivo; un mapa por localidad nunca cierra con el total.

## Línea de base (informe del 2026-12-14)

7352 filas · 285506 bytes · `sha256:a50cf3173b15ac6fca312f040958b40acb3897e2381bf313da7d460978cbcc70`

Columnas: `opciones`, `codigo_departamento`, `departamento`, `crv`, `serie`, `habilitados`, `emitidos`, `no_observados`, `observados`, `anulados`, `en_blanco`, `municipio`, `tipo`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `corte-electoral-balotaje_2024` | Corte Electoral | odc-uy |
| `corte-electoral-elecciones-bps-2026` | Corte Electoral | odc-uy |
| `corte-electoral-elecciones-nacionales-2024` | Corte Electoral | odc-uy |
| `corte-electoral-elecciones_departamentales_y_municipales_2025` | Corte Electoral | odc-uy |

## CLI

```sh
python -m uydatos.elecciones bajar balotaje-2024 totales datos/balotaje.csv
```

[Referencia de la API](../referencia.md)

