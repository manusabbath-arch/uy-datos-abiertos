# `uydatos.censo`

- **Tipo:** `url`
- **Medido:** 2026-11-21
- **Fuente:** INE, tabulados del Censo 2023 (XLSX)
- **Qué trae:** Población oficial por departamento (cuadro 12) y por localidad (cuadro 13), datos ponderados

## Trampa principal

Datos ponderados: la capa de localidades trae otra cifra para la misma localidad (Salto 112.527 acá, 114.043 en la capa), y las localidades de un departamento no suman su fila del cuadro 12 por una o dos personas. El INE corrigió las cifras en mayo de 2026.

## Línea de base (informe del 2026-12-14)

660 filas · 40005 bytes · `sha256:220933b3720117e02942a1ea2ba9652f3024f8cc9d6303f6a841d515666b52cb`

Columnas: `codigo`, `departamento`, `localidad`, `poblacion`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.censo bajar departamentos datos/censo
```

[Referencia de la API](../referencia.md)

