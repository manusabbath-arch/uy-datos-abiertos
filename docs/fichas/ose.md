# `uydatos.ose`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-25
- **Fuente:** OSE, su propio CKAN (`datos.ose.com.uy`)
- **Qué trae:** Calidad del agua potable por localidad y trimestre: coliformes, E. coli, pH, turbidez, color y olor, 2017-T1 a 2025-T4 completos

## Trampa principal

El separador decimal se parte por localidad (35.062 de los 35.070 pH con punto son de Montevideo), el 93,7% de los valores de color son límites de detección `<5`, cuatro filas traen el signo al revés (`>0,2`), el pH llega a 251,0 en una escala de 0 a 14 y una misma muestra aparece con más de un laboratorio.

## Línea de base (informe del 2026-12-14)

son 122 MB y el dataset se actualiza una vez al año: la señal de cambio sale gratis de `ose.recursos_vigentes()` (tamaño y last_modified que declara CKAN) y de `ose.hace_falta_bajar()`; la forma la fija el test `red` de `test_ose.py`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `calidad-de-agua` | OSE | dag-uy |

- `calidad-de-agua`: Revisión: 2026-12-30 · [Evidencia](https://datos.ose.com.uy/api/3/action/package_show?id=calidad-de-agua)

## CLI

```sh
python -m uydatos.ose recursos
```

[Referencia de la API](../referencia.md)

