# `uydatos.anep_egresos`

- **Tipo:** `url`
- **Medido:** 2026-12-24
- **Fuente:** ANEP, Observatorio de la Educación (XLSX)
- **Qué trae:** Egresados de educación pública por departamento y año: 6.° de Primaria (2015–2025), Ciclo Básico (2017–2025) y Bachillerato (2018–2025)

## Trampa principal

Primaria trae decimales de Excel, los años 2020 y 2021 vienen como «2020 (b)» y «2021 (b)», MONTEVIDEO está en mayúsculas y los totales se mezclan con los 19 departamentos.

## Línea de base (informe del 2026-12-14)

588 filas · 186472 bytes · `sha256:754a51d0d3cb41836b7e1a84e761cef33995158ec6086e9ca9ebdee7dadc3506`

Columnas: `nivel`, `anio`, `departamento`, `es_total`, `egresados`, `nota_anio`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.anep_egresos bajar datos/anep_egresos && python -m uydatos.anep_egresos resumen datos/anep_egresos --totales
```

[Referencia de la API](../referencia.md)

