# `uydatos.ancap`

- **Tipo:** `catalogo`
- **Medido:** 2026-10-17
- **Fuente:** ANCAP, catálogo de datos abiertos
- **Qué trae:** Precio máximo al público de combustibles
- **Datasets:** `ancap-precio-combustible-pe`

## Trampa principal

Las columnas Unidad y Valor vienen invertidas, y el archivo apila publicaciones.

## Línea de base (informe del 2026-12-14)

26618 filas · 893940 bytes · `sha256:aacfbc064d4a93d1e4f97b8b6d6b1b7905d50ac75ce970fd71f510c29c6d6801`

Columnas: `anio`, `mes`, `producto`, `precio`, `unidad`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `ancap-precio-combustible-pe` | ANCAP | odc-uy |

## CLI

```sh
python -m uydatos.ancap bajar datos/ancap.csv
```

[Referencia de la API](../referencia.md)

