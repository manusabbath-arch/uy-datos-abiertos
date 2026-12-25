# `uydatos.ideuy`

- **Tipo:** `url`
- **Medido:** 2026-10-17
- **Fuente:** IDE.uy (direcciones.ide.uy)
- **Qué trae:** Coordenadas de una dirección o esquina, con su calidad

## Trampa principal

Ante lo que no encuentra devuelve el centro de la localidad, una puerta vecina u otra calle, sin error.

## Línea de base (informe del 2026-12-14)

necesita una dirección

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.ideuy "Avenida 18 de Julio 1360" --localidad Montevideo --departamento Montevideo
```

[Referencia de la API](../referencia.md)

