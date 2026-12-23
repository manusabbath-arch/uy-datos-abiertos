# Temperatura de INUMET: por qué falló el 21/12 y por qué el umbral no se toca

Fecha: 2026-12-23. Medido con `inumet.descargar("temperatura", ...)` e `inumet.leer_archivo`.

| Medición | Valores | Bytes |
|---|---|---|
| 2026-10-09 (docstring del test) | 332.070 | 12.059.752 |
| Línea de base que leyó el CI (`docs/fuentes.json`) | 402.948 | — |
| 2026-12-21, corrida 50767353964 | 283.233 | 10.290.441 |
| 2026-12-23, desde una máquina local | 404.458 | 14.684.875 |

El 23/12 el archivo va de 2020-01-01 00:00 a 2026-12-23 04:00, con 7 estaciones (entre 51.435 y
60.627 valores cada una), 404.467 líneas y 8 filas sin dato.

El archivo no se recortó: no es una ventana móvil. El 21/12 el CI leyó un archivo con un 30% menos
que la línea de base. Que la causa haya sido una publicación parcial de la fuente o una bajada
incompleta no se pudo determinar. En los dos casos es una alarma legítima, así que
`assert len(serie) > 300_000` queda como está.
