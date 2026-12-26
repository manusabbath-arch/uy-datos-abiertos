# `uydatos.parlamento`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-17
- **Fuente:** Parlamento del Uruguay
- **Qué trae:** Asistencias del Senado y Diputados por legislatura (desde 2005), proyectos entrados (desde 1985), leyes promulgadas, **pedidos de informes de Diputados** (uno por uno, con su estado) y la nómina
- **Datasets:** `parlamento-del-uruguay-asistencias-a-la-camara-de-senadores`, `parlamento-del-uruguay-asistencias-a-la-camara-de-representantes`, `parlamento-del-uruguay-proyectos-entrados-al-parlamento`, `parlamento-del-uruguay-leyes-promulgadas-del-poder-ejecutivo`, `crr-pedidos-de-informes`, `crr-nominarepresentanteslegactual2`

## Trampa principal

Hay 3 a 4 veces más personas que bancas (los suplentes): un ranking sin un mínimo de citaciones no dice nada. No hay identificador de persona, así que los homónimos no se pueden separar. Todos los recursos se llaman csv.

## Línea de base (informe del 2026-12-14)

569 filas · 93774 bytes · `sha256:230146bb4125f21f649ed538ec08b5fbd4b73d58be933b8d2fe93436b0fcf3dc`

Columnas: `fecha`, `asunto`, `carpetas`, `titulo`, `tipo`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `crr-nominarepresentanteslegactual2` | Parlamento del Uruguay | odc-uy |
| `crr-pedidos-de-informes` | Parlamento del Uruguay | odc-uy |
| `parlamento-del-uruguay-asistencias-a-la-camara-de-representantes` | Parlamento del Uruguay | odc-uy |
| `parlamento-del-uruguay-asistencias-a-la-camara-de-senadores` | Parlamento del Uruguay | odc-uy |
| `parlamento-del-uruguay-leyes-promulgadas-del-poder-ejecutivo` | Parlamento del Uruguay | odc-uy |
| `parlamento-del-uruguay-proyectos-entrados-al-parlamento` | Parlamento del Uruguay | odc-uy |

## CLI

```sh
python -m uydatos.parlamento bajar proyectos datos/parlamento
```

[Referencia de la API](../referencia.md)

