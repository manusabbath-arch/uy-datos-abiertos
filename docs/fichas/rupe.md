# `uydatos.rupe`

- **Tipo:** `url`
- **Medido:** 2026-12-13
- **Fuente:** ARCE (RUPE), catálogo de datos abiertos
- **Qué trae:** Si un RUT o una cédula figura en el registro de proveedores, y con qué estado

## Trampa principal

Un dataset por año y un recurso por mes: el vigente es el mes más alto por el nombre, no el último subido. La identificación va en solo dígitos y con puntos el filtro devuelve cero filas.

## Línea de base (informe del 2026-12-14)

118749 filas · 176 bytes · `sha256:c9cde3ab6bc604ad2a33ca00464516e564e27f6d7cd9888efe4601f6df5bcaba`

Columnas: `_id`, `pais_prov`, `identificacion_prov`, `denominacion_social_prov`, `domicilio_fiscal`, `localidad_prov`, `departamento_prov`, `estado_prov`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.rupe 12345678
```

[Referencia de la API](../referencia.md)

