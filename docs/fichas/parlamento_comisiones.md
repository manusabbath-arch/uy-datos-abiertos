# `uydatos.parlamento_comisiones`

- **Tipo:** `url`
- **Medido:** 2026-12-13
- **Fuente:** Parlamento, datos abiertos y páginas de comisión
- **Qué trae:** Cuándo se reúne cada comisión y con qué orden del día, qué tiene a estudio, su correo y qué quedó asentado en cada acta

## Trampa principal

A quién recibió una comisión no está en el export: está en el HTML, en texto libre. Una citación anulada sigue en la lista, las especiales tienen fecha de cese futura y los exports usan el nodo del sitio.

## Línea de base (informe del 2026-12-14)

10 filas · 58765 bytes · `sha256:70102ff5d951c143cadb7bce386dd128b213680c289891262beece6df59f8ccf`

Columnas: `fecha`, `acta`, `version_taquigrafica`, `asuntos`, `entrados`, `temas`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.parlamento_comisiones agenda diputados 2026-01-01 2026-01-31
```

[Referencia de la API](../referencia.md)

