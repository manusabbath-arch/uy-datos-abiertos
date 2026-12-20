# Estado del roadmap delegado

Lo edita solo el agente, según `docs/2026-12-20-masterplan-haiku.md`. Estados: `pendiente`,
`en curso`, `roja-esperada` (solo T1 y T4, ver el masterplan), `hecha`, `bloqueada`. En `Nota` va el sha del commit si está `hecha`, o el motivo si
está `bloqueada`.

| Tarea | Fase | Depende de | Estado | Fecha | Nota |
|---|---|---|---|---|---|
| T1 · test README ↔ manifiesto | F1 | — | bloqueada | 2026-12-20 | Test escrito, falla en main con 13 faltantes (es y en), como pide su «Hecho cuando». El paso 9 exige CI verde antes de `hecha`, y T2 depende de T1 hecha: falta decidir cómo cerrar el par T1+T2 (ver resumen) |
| T2 · 13 filas del README (es/en) | F1 | T1 | bloqueada | 2026-12-20 | Sin `REGISTRO` en `arce_adjudicaciones` y `opp_fdi`: la trampa de la fila sale de `REGISTRO["trampa"]` (regla 2), y esos dos no lo tienen. Sus trampas están en `docs/2026-12-14-arce-adjudicaciones.md` y `docs/2026-12-14-opp-fdi.md` como listas de varios puntos, no como una frase. Falta decidir qué texto va en la fila o agregarles `REGISTRO` antes |
| T3 · inventario `__init__` y CLI | F1 | T1 | pendiente | | |
| T4 · test línea de base ↔ manifiesto | F2 | — | pendiente | | |
| T5 · línea de base de los 14 | F2 | T4 | pendiente | | |
| T6.1 · registro: offline | F3 | — | pendiente | | |
| T6.2 · registro: económicos | F3 | T6.1 | pendiente | | |
| T6.3 · registro: INE | F3 | T6.2 | pendiente | | |
| T6.4 · registro: agro | F3 | T6.3 | pendiente | | |
| T6.5 · registro: agua y clima | F3 | T6.4 | pendiente | | |
| T6.6 · registro: Estado | F3 | T6.5 | pendiente | | |
| T6.7 · registro: cívicos | F3 | T6.6 | pendiente | | |
| T6.8 · registro: territoriales y catálogo | F3 | T6.7 | pendiente | | |
| T7 · bajada reanudable (#36) | F4 | — | pendiente | | |
