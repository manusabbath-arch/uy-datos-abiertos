# Estado del roadmap delegado

Lo edita solo el agente, según `docs/2026-12-20-masterplan-haiku.md`. Estados: `pendiente`,
`en curso`, `roja-esperada` (solo T1 y T4, ver el masterplan), `hecha`, `bloqueada`. En `Nota` va el sha del commit si está `hecha`, o el motivo si
está `bloqueada`.

| Tarea | Fase | Depende de | Estado | Fecha | Nota |
|---|---|---|---|---|---|
| T1 · test README ↔ manifiesto | F1 | — | hecha | 2026-12-20 | 7a3569c (test; pasa tras f8230e6) |
| T2 · 13 filas del README (es/en) | F1 | T1 | hecha | 2026-12-20 | f8230e6; trampas de arce_adjudicaciones y opp_fdi corregidas a fuentes.FUENTES en el commit siguiente, a revisar |
| T3 · inventario `__init__` y CLI | F1 | T1 | hecha | 2026-12-20 | 3d2990f (issue #127 abierto por espacios_culturales) |
| T4 · test línea de base ↔ manifiesto | F2 | — | roja-esperada | 2026-12-20 | 197388d (falla con los 14 faltantes; pasa tras T5) |
| T5 · línea de base de los 14 | F2 | T4 | bloqueada | 2026-12-20 | 13 de 14 en docs/fuentes.json. Bloqueada: opp_fdi. El tablero de OPP rechaza con 403 los pedidos desde fuera de Uruguay (PR #75); el CI lo declara no verificable (run 50652149722). Hace falta una conexión uruguaya o un motivo en PENDIENTES, que está fuera de los archivos de T5 |
| T6.1 · registro: offline | F3 | — | pendiente | | |
| T6.2 · registro: económicos | F3 | T6.1 | pendiente | | |
| T6.3 · registro: INE | F3 | T6.2 | pendiente | | |
| T6.4 · registro: agro | F3 | T6.3 | pendiente | | |
| T6.5 · registro: agua y clima | F3 | T6.4 | pendiente | | |
| T6.6 · registro: Estado | F3 | T6.5 | pendiente | | |
| T6.7 · registro: cívicos | F3 | T6.6 | pendiente | | |
| T6.8 · registro: territoriales y catálogo | F3 | T6.7 | pendiente | | |
| T7 · bajada reanudable (#36) | F4 | — | pendiente | | |
