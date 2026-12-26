# `uydatos.inia`

- **Tipo:** `catalogo`
- **Medido:** 2026-12-23
- **Fuente:** INIA-GRAS, cinco estaciones: Salto Grande (por defecto), Las Brujas, La Estanzuela, Tacuarembó y Treinta y Tres
- **Qué trae:** Lluvia y temperaturas diarias, normales y anomalías; la serie arranca entre 1965 y 1978 según la estación
- **Datasets:** `inia-precipitacion-temps-extremas-sg`, `inia-precipitacion-temps-extremas-lb`, `inia-precipitacion-temps-extremas-le`, `inia-precipitacion-temps-extremas-tb`, `inia-precipitacion-temps-extremas-tyt`

## Trampa principal

El día va de 9:00 a 9:00; un vacío es nulo, no cero.

## Línea de base (informe del 2026-12-14)

101154 filas · 2494274 bytes · `sha256:1d046c3ba62f61b0fd629c78fdd00dc054cf20bdf7822afa91c26d1feefe5fee`

Columnas: `fecha`, `temperaturaMaxima`, `temperaturaMinima`, `pluviometro`

## Licencia

| Dataset | Proveedor | Licencia |
|---|---|---|
| `inia-precipitacion-temps-extremas-lb` | INIA | odc-uy |
| `inia-precipitacion-temps-extremas-le` | INIA | odc-uy |
| `inia-precipitacion-temps-extremas-sg` | INIA | odc-uy |
| `inia-precipitacion-temps-extremas-tb` | INIA | odc-uy |
| `inia-precipitacion-temps-extremas-tyt` | INIA | odc-uy |

## CLI

```sh
python -m uydatos.inia bajar datos/inia && python -m uydatos.inia resumen datos/inia
```

[Referencia de la API](../referencia.md)

