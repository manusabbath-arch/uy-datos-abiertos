# `uydatos.presupuesto_montevideo`

- **Tipo:** `url`
- **Medido:** 2026-12-18
- **Fuente:** Intendencia de Montevideo, balance 2025 (CKAN)
- **Qué trae:** Ingresos y egresos del ejercicio, con importes decimales y procedencia

## Trampa principal

Autorizado y recaudado no son equivalentes; incorporado no acredita pago; hay importes negativos.

## Línea de base (informe del 2026-12-14)

21191 filas · 399012 bytes · `sha256:2b4690619073bae5295f77ddcdeb628c1031a9b555886c1b89605e9a699ff575`

Columnas: `ingresos.ejercicio`, `ingresos.cuenta`, `ingresos.descripcion_cuenta`, `ingresos.balance`, `ingresos.financiamiento`, `ingresos.capitulo`, `ingresos.descripcion_capitulo`, `ingresos.monto_autorizado`, `ingresos.monto_recaudado`, `ingresos.capitulo_corr`, `ingresos.desc_capitulo_corr`, `ingresos.capitulo_agrup`, `ingresos.desc_capitulo_agrup`, `egresos.ejercicio`, `egresos.centro_gestor`, `egresos.descripcion_centro_gestor`, `egresos.area_funcional`, `egresos.descripcion_area_funcional`, `egresos.pos_presupuestaria`, `egresos.descripcion_pos_presupuestaria`, `egresos.fondos`, `egresos.descripcion_fondos`, `egresos.anio_incorporado`, `egresos.anio_presupuesto`, `egresos.codigo_departamento`, `egresos.descripcion_departamento`, `egresos.codigo_actividad`, `egresos.descripcion_actividad`, `egresos.codigo_derivado`, `egresos.descripcion_derivado`, `egresos.tipo_financiamiento`, `egresos.balance`, `egresos.clasificacion_egresos`, `egresos.monto_incorporado`, `egresos.monto_autorizado`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.presupuesto_montevideo resumen datos/presupuesto/balancepresupuesto2025.zip
```

[Referencia de la API](../referencia.md)

