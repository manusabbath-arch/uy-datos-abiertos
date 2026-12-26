# `uydatos.mtop_omnibus`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-19
- **Fuente:** MTOP, Dirección Nacional de Transporte (catálogo)
- **Qué trae:** Horarios de ómnibus interdepartamentales e internacionales, parada por parada, con su vigencia
- **Datasets:** `ministerio-de-transporte-y-obras-publicas-horarios-de-omnibus-en-lineas-interdepartamentales`

## Trampa principal

El CSV viene en cp1252 (`Bº. LAS FLORES`, `EL NORTEÑO`), `Id.Turno` se repite en cada parada (1.203 turnos en 8.300 filas), `Recorrido` y `Dias` son listas separadas por coma (`Fe` = feriados) y 53 filas tienen destinos internacionales.

## Línea de base (informe del 2026-12-14)

8353 filas · 1350713 bytes · `sha256:cfb85ed99aca0a72ef91d6cae9110ab6265fb93ebe5cfdd167f02af0faaf0ea2`

Columnas: `empresa`, `origen`, `depto_origen`, `destino`, `depto_destino`, `h_salida`, `h_llegada`, `recorrido`, `dias`, `lugar`, `depto_lugar`, `hora`, `f_inicio`, `f_fin`, `id_turno`, `cod_empresa`, `cod_linea`, `cod_origen`, `cod_destino`, `cod_lugar`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.mtop_omnibus bajar datos/mtop_omnibus && python -m uydatos.mtop_omnibus filas datos/mtop_omnibus/horarios_largadistancia_dnt.csv --empresa COPSA --dia Fe
```

[Referencia de la API](../referencia.md)

