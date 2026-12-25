# `uydatos.aliviaderos`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo
- **Qué trae:** Sensores de nivel de los aliviaderos de Punta Carretas, Montevideo
- **Datasets:** `intendencia-montevideo-aliviaderos`

## Trampa principal

No son descargas sino tres sensores de nivel; la marea dejó de reportar en 2026, hay instantes con dos valores distintos y la URL de la vista de 24 h está mal escrita en el catálogo (devuelve JSON).

## Línea de base (informe del 2026-12-14)

3 filas · 169593 bytes · `sha256:9b472adfa36c78b0956fe2a575e6d27e2f50a68f58621df5de67d01c465f65fc`

Columnas: `fecha`, `estacion`, `lon`, `lat`, `nivel`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-aliviaderos` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.aliviaderos bajar datos/aliviaderos && python -m uydatos.aliviaderos resumen datos/aliviaderos/ultimas_24h.csv
```

[Referencia de la API](../referencia.md)

