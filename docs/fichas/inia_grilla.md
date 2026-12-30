# `uydatos.inia_grilla`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-09
- **Fuente:** INIA-GRAS, balance hídrico por grilla (catálogo de datos abiertos)
- **Qué trae:** IBH, ANR y PAD por celda de 30 km, por década y mes, desde 2000
- **Datasets:** `inia-ibh-por-grilla`, `inia-anr-por-grilla`, `inia-pad-por-grilla`

## Trampa principal

El recurso «ANR 2022» baja el archivo de PAD, el IBH de 2003 viene vacío, el formato (id, coordenadas) cambia entre años y las columnas no están en orden; son salidas de un modelo para una pastura, no mediciones, y la fuente no declara umbrales de sequía.

## Línea de base (informe del 2026-12-14)

179 filas · 159956 bytes · `sha256:03a903e0e17e4d3998182c3cb664549d3235f119618f9c3c15238a0192aa9adc`

Columnas: `lon`, `lat`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `inia-anr-por-grilla` | INIA | odc-uy |
| `inia-ibh-por-grilla` | INIA | odc-uy |
| `inia-pad-por-grilla` | INIA | odc-uy |

- `inia-anr-por-grilla`: Revisión: 2026-12-30 · [Evidencia](https://catalogodatos.gub.uy/api/3/action/package_show?id=inia-anr-por-grilla)
- `inia-ibh-por-grilla`: Revisión: 2026-12-30 · [Evidencia](https://catalogodatos.gub.uy/api/3/action/package_show?id=inia-ibh-por-grilla)
- `inia-pad-por-grilla`: Revisión: 2026-12-30 · [Evidencia](https://catalogodatos.gub.uy/api/3/action/package_show?id=inia-pad-por-grilla)

## CLI

```sh
python -m uydatos.inia_grilla bajar ibh 2025 datos/ibh_2025.csv && python -m uydatos.inia_grilla ver ibh datos/ibh_2025.csv 2025 -34.9 -56.2
```

[Referencia de la API](../referencia.md)

