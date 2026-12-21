# Estado del roadmap delegado

Lo edita solo el agente, según `docs/2026-12-20-masterplan-haiku.md`. Estados: `pendiente`,
`en curso`, `roja-esperada` (solo T1 y T4, ver el masterplan), `hecha`, `bloqueada`. En `Nota` va el sha del commit si está `hecha`, o el motivo si
está `bloqueada`.

| Tarea | Fase | Depende de | Estado | Fecha | Nota |
|---|---|---|---|---|---|
| T1 · test README ↔ manifiesto | F1 | — | hecha | 2026-12-20 | 7a3569c (test; pasa tras f8230e6) |
| T2 · 13 filas del README (es/en) | F1 | T1 | hecha | 2026-12-20 | f8230e6; trampas de arce_adjudicaciones y opp_fdi corregidas a fuentes.FUENTES en el commit siguiente, a revisar |
| T3 · inventario `__init__` y CLI | F1 | T1 | hecha | 2026-12-20 | 3d2990f (issue #127 abierto por espacios_culturales) |
| T4 · test línea de base ↔ manifiesto | F2 | — | hecha | 2026-12-20 | 197388d (test; pasa con e7701b4) |
| T5 · línea de base de los 14 | F2 | T4 | hecha | 2026-12-20 | e7701b4; 13 de 14 en docs/fuentes.json, opp_fdi en PENDIENTES con el motivo del 403 (PR #75) y sin línea de base hasta correrlo desde una conexión uruguaya |
| T6.1 · registro: offline | F3 | — | hecha | 2026-12-20 | 85d556e (rut y feriados; semanas ya estaba) |
| T6.2 · registro: económicos | F3 | T6.1 | hecha | 2026-12-20 | 3b8c382 (bcu, ancap_ventas, ursea, indec; ancap e ibge ya estaban) |
| T6.3 · registro: INE | F3 | T6.2 | hecha | 2026-12-20 | b067220 (suite y CLI iguales; sha contra datos reales pendiente: www5.ine.gub.uy bloqueado por el proxy) |
| T6.4 · registro: agro | F3 | T6.3 | hecha | 2026-12-20 | cc2af37 (inia, inia_grilla y diea_tierra con sha igual; inac_hacienda e inale_leche sin verificar: proxy 403) |
| T6.5 · registro: agua y clima | F3 | T6.4 | hecha | 2026-12-20 | 54768ad (suite y CLI iguales; ina con código viejo = nuevo; inumet ok; dinagua sin verificar: proxy 403; motivos byte a byte) |
| T6.6 · registro: Estado | F3 | T6.5 | hecha | 2026-12-20 | 016667a (suite y CLI iguales; dgi con código viejo = nuevo; bps e impo sin verificar: proxy 403) |
| T6.7 · registro: cívicos | F3 | T6.6 | hecha | 2026-12-20 | 06188cb (suite y CLI iguales; 5 con sha igual, 2 cambian con la fuente y el nuevo = viejo; parlamento sin verificar: 405 del servidor) |
| T6.8 · registro: territoriales y catálogo | F3 | T6.7 | hecha | 2026-12-20 | c3acf16 (suite y CLI iguales; motivos byte a byte; limites ok, nuevo = viejo salvo timeStamp; capas sin verificar: 403 del servidor) |
| T6.9 · registro: restantes (hojas, opp_fdi, arce_adjudicaciones) | F3 | T6.8 | hecha | 2026-12-20 | 7f31b2f (60 de 60 con REGISTRO; suite y CLI iguales; motivos byte a byte; arce ok, nuevo = viejo salvo pubDate) |
| T7 · bajada reanudable (#36) | F4 | — | hecha | 2026-12-20 | 12c59e2 (la reanudación y la bajada lenta ya estaban; se agregan los dos casos que faltaban) |
| T8 · base estable de las vistas del día | F4 | — | hecha | 2026-12-20 | e385275 (filas iguales en dos horas: 19:08 y 20:19 UTC) |
