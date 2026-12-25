# `uydatos.ose_consumo`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-17
- **Fuente:** OSE
- **Qué trae:** Consumo de agua y conexiones de agua y saneamiento por departamento y tarifa

## Trampa principal

Siete consumos negativos y dos ceros; las conexiones traen una quinta tarifa «Otros»; saneamiento no publica Montevideo; faltan combinaciones mes × departamento × tarifa y «fecha_foto» es el día de extracción, no el mes.

## Línea de base (informe del 2026-12-14)

9044 filas · 1166751 bytes · `sha256:7a6b969071b2c08dac40b094e335179e2498f263c69043b461ad2beb06477341`

Columnas: `mes`, `departamento`, `tarifa`, `consumo_m3`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ose_consumo bajar datos/ose_consumo && python -m uydatos.ose_consumo resumen datos/ose_consumo/consumos_m3_departamento.csv
```

[Referencia de la API](../referencia.md)

