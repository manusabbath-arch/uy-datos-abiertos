# `uydatos.capas`

- **Tipo:** `url`
- **Medido:** 2026-12-13
- **Fuente:** DINAGUA, Ambiente, MTOP y PMB (WFS)
- **Qué trae:** Cuencas (5 niveles), áreas protegidas, playas, planos de balnearios, aguas navegables, lagunas y asentamientos irregulares

## Trampa principal

La capa «balnearios» son 1.110 planos de fraccionamiento de 206 balnearios, con nombres de propietarios que no se piden. Los asentamientos son de 2014 y traen los departamentos mal codificados.

## Línea de base (informe del 2026-12-14)

237 filas · 54779 bytes · `sha256:b17704ef1d5307e890d441a61234ae2950e3916cbd30203f6fd2dde769cc9184`

Columnas: `codigo`, `nombre`, `departamento`, `datos`, `bbox`, `punto`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.capas bajar playas datos/capas
```

[Referencia de la API](../referencia.md)

