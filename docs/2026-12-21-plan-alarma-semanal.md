# Plan: que la corrida semanal vuelva a avisar

Para un agente que lo ejecuta sin la conversación que lo originó. Leerlo entero antes de empezar.
Rama nueva desde `main`: `fix/alarma-semanal`. Tests sin red:
`uv run --with openpyxl --with xlrd --with-editable ".[test]" pytest -q`. Tests con red: los
mismos con `-m red`.

## El problema, medido el 2026-12-21

El trabajo `fuentes-reales` de `.github/workflows/tests.yml` (cron de los lunes) **falló en las
once corridas programadas que existen**, desde la primera, el 2026-10-12. Una alarma que siempre
está en rojo no avisa nada: un cambio real de una fuente queda mezclado con el ruido.

La corrida 50767353964 (2026-12-21) dio `11 failed, 59 passed`. Las fallas son de dos clases
distintas que hoy se ven igual:

| Clase | Tests | Error |
|---|---|---|
| **La fuente no contesta al runner** | 7 de `test_capas.py` (`ambiente.gub.uy`, WFS), `test_opp_fdi.py::test_contra_el_tablero_de_la_opp` | `ErrorDeRed` con 403 |
| **La fuente no contesta al runner** (o cambió) | `test_fuentes.py::test_parlamento_senado_actual_y_leyes` | `ErrorDeRed` con **405**, no 403. Falla igual el 16/11 y el 30/11 |
| **La fuente cambió** | `test_fuentes.py::test_inumet_temperatura_contrato` | `assert 283233 > 300000`. El docstring del test dice 332.070 valores medidos el 09/10 |

El conjunto de tests rojos cambia de semana en semana (el 16/11 fallaban `sanciones`,
`verificar` y un test de INUMET; el 30/11, `compras`), y eso confirma que el rojo dejó de ser
información.

Supuesto, sin verificar: la insignia `tests` del README muestra la última corrida del workflow en
`main` sea cual sea el evento, así que la corrida programada la pone en rojo aunque el paquete
esté sano. Verificarlo en T4.

## Specs

- S1. Un test `red` que falla porque la fuente **no contestó** (`uydatos.red.ErrorDeRed` sin código,
  con un 5xx o con un bloqueo: 403, 405, 408 o 429; ver L6) no pone el trabajo en rojo.
  Queda listado, con el test, la URL y el código, en el resumen de la corrida (`$GITHUB_STEP_SUMMARY`) y en el artefacto que ya se sube.
- S2. Un test `red` que falla por cualquier otro motivo (un `assert`, `DatosInvalidos` o
  cualquier excepción que no sea `ErrorDeRed`), o porque la dirección ya no existe (404, 410 y
  los demás 4xx), sigue poniendo el trabajo en rojo. Eso es la alarma.
- S3. «No contesta» no es «está bien»: no se marca como `passed`. Se reporta como su propia
  categoría (por ejemplo `xfail` con motivo, o una sección aparte del resumen). No se borra ni se
  saltea en silencio ningún test.
- S4. La caída de INUMET se **mide** antes de tocar el umbral. No se baja el `300_000` para que
  pase: primero se cuenta el archivo real (filas, rango de fechas, estaciones) y se explica la
  diferencia con los 332.070 del 09/10. Si el archivo se recortó (por ejemplo, ventana móvil), el
  test pasa a comprobar esa forma nueva y el docstring lleva la medición con fecha.
- S5. El 405 de parlamento se mide desde una máquina que no sea un runner. Si también da 405 ahí,
  el endpoint cambió y es un bug del lector, con su propio test. Si responde, es un bloqueo al
  runner y cae en S1.

## Tasks

- [x] T1 (S4) — Bajar el archivo real de temperatura de INUMET con `inumet.descargar`, contar
  filas, fechas mínima y máxima y estaciones. Escribir la medición en
  `docs/2026-12-2X-inumet-temperatura-medicion.md`, siguiendo el estilo de los otros
  `*-medicion.md`. Ajustar `test_inumet_temperatura_contrato` a lo medido. Commit propio.
- [x] T2 (S5) — Medir el endpoint de parlamento con `uydatos.red` desde la máquina local. Anotar el
  resultado en el mismo commit que lo resuelva (bug del lector o caso de S1).
- [x] T3 (S1, S2, S3) — Un hook en `tests/conftest.py` (`pytest_runtest_makereport`) que, **solo
  para tests marcados `red`**, convierta un `ErrorDeRed` en un resultado distinto de `failed` y
  deje una línea por caso en un archivo (por ejemplo `informes/no-contesta.json`). RED primero:
  con `pytester`, un test `red` que levanta `ErrorDeRed` hoy cuenta como `failed`; otro que hace un
  `assert` falso debe seguir contando como `failed` después del cambio. Tests sin red, sin salir a
  internet.
- [x] T4 (S1) — En `tests.yml`, un paso `if: always()` que vuelque ese archivo en
  `$GITHUB_STEP_SUMMARY` con el título «No contestaron», y sumar el archivo al
  `upload-artifact`. Verificar el supuesto de la insignia; si se confirma, mover el trabajo
  `fuentes-reales` a su propio workflow (`fuentes.yml`) para que la insignia del README vuelva a
  decir solo si el paquete pasa sus tests.
- [x] T5 — Lanzar el workflow con `workflow_dispatch` en la rama y comprobar: verde si solo
  fallan fuentes que no contestan; rojo si se rompe un contrato. Pegar el enlace de la corrida en
  el PR.

## Qué no hacer

- No reintentar más veces, no cambiar el User-Agent para pasar el bloqueo, no usar proxies: un
  servidor que rechaza al runner no se esquiva desde el paquete.
- No marcar tests con `skip` fijo por fuente. La categoría «no contesta» se decide en cada corrida
  por la excepción, no por una lista a mano que nadie revisa.
- No tocar los lectores salvo que T2 encuentre un bug real.

## Pendiente de decidir (no bloquea T1–T5)

Una fuente que no contesta **varias semanas seguidas** también es noticia. Una opción es abrir o
actualizar un issue automático después de N corridas; queda para cuando haya historia de S1.

## Log

- L1 (2026-12-21): plan escrito a partir de la auditoría de oportunidades, con las corridas
  programadas revisadas con `gh run list --event schedule` y `gh run view --log-failed`.
- L2 (2026-12-23): T1, el archivo completo tiene 404.458 valores; el umbral no cambia
  (`docs/2026-12-23-inumet-temperatura-medicion.md`).
- L3 (2026-12-23): T2, desde una máquina local `asistencias-senado` y `leyes` contestan, así que el
  405 es un bloqueo al runner (caso S1). Apareció otra cosa: `leer_leyes` rechaza el archivo porque
  la ley 20559 figura dos veces (filas 6 y 13, con distinta fecha y número de diario). Es un cambio
  real de la fuente y el test queda en rojo; se trata aparte.
- L4 (2026-12-23): T4, el supuesto de la insignia se confirma con la documentación de GitHub. En vez de
  crear `fuentes.yml`, la insignia pide `?event=push`: dice lo mismo (si el paquete pasa sus tests) sin
  partir el workflow.
- L5 (2026-12-23): T5, corrida manual 51265857770 en la rama: verde, 63 aprobados y 11 sin respuesta.
  El rojo ante un contrato roto se probó sin red (`tests/test_no_contesta.py`), no en el runner: ahí
  Parlamento contesta 405 antes de llegar a la ley duplicada.
- L6 (2026-12-23): S1 decía «con cualquier código», y así un 404 o un 410 quedaba en verde. Esos códigos
  son una respuesta: la dirección cambió y esperar no lo arregla. S1 y S2 se corrigen. Los tests `red` que
  pasan por `verificar` usan `verificar_real` (`tests/conftest.py`), que vuelve a levantar el error de red.
