# `uydatos.comap`

- **Tipo:** `url`
- **Medido:** 2026-12-30
- **Fuente:** MEF, COMAP (XLSX del sitio)
- **Qué trae:** Proyectos de inversión que la COMAP recomendó aprobar, uno por fila: empresa, RUT, sector, ministerio, decreto e inversión, desde 2025

## Trampa principal

Es la recomendación, no la aprobación ni lo exonerado; un solo proyecto es el 78 % de la inversión de 2025; la hoja de 2025 declara 1.048.576 filas y trae 1.207 proyectos.

## Línea de base (informe del 2026-12-14)

951 filas · 130001 bytes · `sha256:2d336672701b3fe1c77bf292e8f688aad614c3735d4eabdf1b3b4181e92ecd02`

Columnas: `proyecto`, `tramite`, `fecha`, `razon_social`, `rut`, `rut_estado`, `sector`, `ministerio`, `decreto`, `inversion_total_ui`, `inversion_total_usd`, `inversion_promovida_usd`, `actividad`

## Licencia

No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md).

## CLI

```sh
python -m uydatos.comap bajar datos/comap.xlsx --anio 2025 && python -m uydatos.comap resumen datos/comap.xlsx
```

[Referencia de la API](../referencia.md)

