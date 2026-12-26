# `uydatos.salto_grande`

- **Tipo:** `url`
- **Medido:** 2026-10-17
- **Fuente:** Comisión Técnica Mixta de Salto Grande (SOAP)
- **Qué trae:** Estaciones hidrometeorológicas de la cuenca del río Uruguay

## Trampa principal

El arreglo SOAP encoded se llama item: buscar Estacion da lista vacía sin error.

## Línea de base (informe del 2026-12-14)

necesita una estación y una variable

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.salto_grande bajar datos/estaciones.xml
```

[Referencia de la API](../referencia.md)

