# `uydatos.funcionariado_im`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-21
- **Fuente:** Intendencia de Montevideo (CKAN)
- **Qué trae:** Funcionariado activo por año: demografía por sexo y franja etaria, y vínculos por dependencia, escalafón y régimen
- **Datasets:** `intendencia-montevideo-datos-funcionariado`

## Trampa principal

Dos tablas anuales sin PII cuyos totales por mes no coinciden (2026-01: 7.977 contra 7.998); el año y la tabla salen del nombre del recurso y una combinación ausente no es un cero.

## Línea de base (informe del 2026-12-14)

4015 filas · 308307 bytes · `sha256:3441f09245e3a64a370ffe21250973d401730aacf9203844be7f67b21daa66ec`

Columnas: `demograficos.sexo`, `demograficos.rango_etario`, `demograficos.periodo`, `demograficos.cant_func`, `vinculos.cod_dependencia`, `vinculos.nom_dependencia`, `vinculos.escalafon`, `vinculos.reg_contratacion`, `vinculos.periodo`, `vinculos.cant_func`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.funcionariado_im bajar datos/funcionariado 2026 && python -m uydatos.funcionariado_im resumen datos/funcionariado/demograficos_2026.csv demograficos
```

[Referencia de la API](../referencia.md)

