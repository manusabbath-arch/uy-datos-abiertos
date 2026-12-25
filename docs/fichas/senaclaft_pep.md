# `uydatos.senaclaft_pep`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-13
- **Fuente:** SENACLAFT, catálogo de datos abiertos
- **Qué trae:** Si una cédula figura en la lista de Personas Expuestas Políticamente, y con qué cargo
- **Datasets:** `senaclaft-personas_expuestas_politicamente`

## Trampa principal

La cédula está en solo dígitos: buscada con puntos y guion devuelve cero filas, que se lee como «no es PEP».

## Línea de base (informe del 2026-12-14)

5595 filas · 74 bytes · `sha256:431b2add20d1d01bc2f29a4711c52c91ef9c6bd6917409fd9c7193a9c26469ba`

Columnas: `_id`, `CI`, `NOMBRE`, `CARGO`, `ORGANISMO`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `senaclaft-personas_expuestas_politicamente` | SENACLAFT | odc-uy |

## CLI

```sh
python -m uydatos.senaclaft_pep 12345678
```

[Referencia de la API](../referencia.md)

