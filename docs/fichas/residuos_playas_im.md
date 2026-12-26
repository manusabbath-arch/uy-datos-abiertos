# `uydatos.residuos_playas_im`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo
- **Qué trae:** Residuos retirados de las playas de Montevideo, en kg por mes
- **Datasets:** `intendencia-montevideo-residuos-retirados-por-playa`

## Trampa principal

Tres (mes, playa) repetidos que no se suman (uno copia el mes anterior), kg estimado por bolsas y 8 de 25 nombres que no coinciden con el monitoreo de agua.

## Línea de base (informe del 2026-12-14)

1159 filas · 41552 bytes · `sha256:d094b62f86b780f7e24e0e196f0f7820863588c174fe2c92f4bdc27acec3b9c1`

Columnas: `mes`, `playa`, `clave`, `sector`, `kg`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `intendencia-montevideo-residuos-retirados-por-playa` | Intendencia de Montevideo | odc-uy |

## CLI

```sh
python -m uydatos.residuos_playas_im bajar datos/residuos && python -m uydatos.residuos_playas_im resumen datos/residuos/datos.csv
```

[Referencia de la API](../referencia.md)

