# `uydatos.polen`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo y Facultad de Ciencias, Udelar
- **Qué trae:** Polen y esporas de hongos en el aire de Montevideo
- **Datasets:** `intendencia-montevideo-monitoreo-de-polen-y-esporas-fungicas-en-el-aire-de-montevideo`

## Trampa principal

Una celda vacía no es cero, cada fecha cubre una ventana de 24 a 144 h con huecos de meses, la columna `otras` cambia de significado y el nivel de la fila no siempre es el máximo de sus grupos.

## Línea de base (informe del 2026-12-14)

508 filas · 150820 bytes · `sha256:2bb7e38cc1105e2eb9e972bfa878c3c21256b4cafd963d88626e2641ae339b10`

Columnas: `fecha`, `reportado`, `tipo_muestra`, `nivel`, `con_dato`, `sin_dato`, `ventanas_min`, `ventana_min`, `nivel_maximo_de_grupos`, `nivel_distinto`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-monitoreo-de-polen-y-esporas-fungicas-en-el-aire-de-montevideo` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.polen ultimos datos/polen/polen_2026.csv 7
```

[Referencia de la API](../referencia.md)

