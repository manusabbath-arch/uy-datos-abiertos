# `uydatos.espacios_culturales`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-23
- **Fuente:** Intendencia de Montevideo
- **Qué trae:** Bibliotecas, museos, teatros y otros espacios culturales de Montevideo, y los más cercanos a un punto
- **Datasets:** `intendencia-montevideo-espacios-culturales`

## Trampa principal

183 de las 249 filas son espacios descentralizados: sin filtrar por tipo, lo más cercano casi nunca es una biblioteca o un museo; no trae agenda ni horarios y la fuente no declara licencia.

## Línea de base (informe del 2026-12-14)

249 filas · 47063 bytes · `sha256:b3de2ea3c9a73b428139671697f1a62430cdb2c297e378fb2236c007018454c3`

Columnas: `tipo`, `gestion`, `nombre`, `direccion`, `telefono`, `web`, `correo`, `informacion`, `municipio`, `lat`, `lon`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-espacios-culturales` | Intendencia de Montevideo | no declara |

## CLI

```sh
python -m uydatos.espacios_culturales bajar datos/espacios.csv && python -m uydatos.espacios_culturales cerca datos/espacios.csv -34.9 -56.17 --tipo Biblioteca
```

[Referencia de la API](../referencia.md)

