# `uydatos.limnigrafos`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo
- **Qué trae:** Nivel de agua de dos estaciones, medido por limnígrafos
- **Datasets:** `intendencia-montevideo-limnigrafo`

## Trampa principal

El cero de cada estación es un piso (el de Ejido y La Paz cambió en 2025), hay años enteros con una línea plana y huecos de semanas; la unidad no está declarada.

## Línea de base (informe del 2026-12-14)

2 filas · 26436 bytes · `sha256:6c4051e2e35ed192e8b431dc1c1bcaba2223c3c195c3f6cd98dc6b4f96497642`

Columnas: `fecha`, `estacion`, `lon`, `lat`, `nivel`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-limnigrafo` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.limnigrafos bajar datos/limnigrafos && python -m uydatos.limnigrafos cambio datos/limnigrafos/ultimas_24h.csv 4
```

[Referencia de la API](../referencia.md)

