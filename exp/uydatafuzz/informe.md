# UYDataFuzz Fase 1 — informe crítico

Fecha: 2026-11-29. Rama `exp/uydatafuzz` @ 87aa625 + commits 7f0d463 y b4c152c
(worktree `.claude/worktrees/uydatafuzz` de uy-datos-abiertos). Protocolo preregistrado:
`exp/uydatafuzz/protocolo.md`. Bitácora completa: `odd/tasks/uydatafuzz.md`.

## Resumen ejecutivo, en números medidos

- Línea base (suite previa): 607 passed, 39 deselected (marker `red`), 3,02 s.
- Propiedades agregadas: 37 (31 verdes + 6 `xfail(strict)`), 2,9-4,0 s.
- Mutaciones deliberadas: 21 (7 por módulo). Suite previa: 15/21 (71 %). Con propiedades:
  21/21 (100 %). Cero sobrevivientes. Duración: 287,6 s.
- Mutantes que SOLO las propiedades matan: 6 (R2, R5, B1, B6, O4, O5) — el criterio de
  éxito del prereg pedía ≥2.
- Cobertura de línea de rut+bcu+ose: 76 % → 77 % (87 → 82 líneas de 359). El contraste con
  el salto del mutation score es el hallazgo metodológico central: la cobertura no mide la
  fuerza del test.
- Defectos confirmados independientemente: E1, E2 y E6 (DEFECT según el verificador
  delegado). E5a/E5b confirmados por ejecución del padre pero sin verificación independiente
  (tres rutas de delegación agotadas). E3 en disputa (verificador: EXPECTED; padre: DEFECT).
  E4: debilidad de especificación, no bug.

## Veredictos de la verificación independiente (T5)

Primer verificador (gpt-4o-mini, delegado, sin ver mis conclusiones): ejecutó los probes y
juzgó contra los docstrings. Salidas observadas idénticas a las del probe original en todos
los casos que pudo ejecutar.

| Id | Comportamiento observado (por ejecución, reproducible) | Verificador | Padre | Severidad |
|----|--------------------------------------------------------|-------------|-------|-----------|
| E1 | `normalizar(0.5, 12)` → `('000000000005', None)`: float no entero, el punto se borra y la fracción se pega | DEFECT | DEFECT | S2 |
| E2 | `validar_rut('00')` → `('valido', '000000000000')`: solo el `0` literal cae en `vacio_o_cero` | DEFECT | DEFECT | S1 |
| E3 | `validar_rut(-12345678919)` → `('dv_ok_estructura_rara', '012345678919')`: el signo se pierde | EXPECTED (1.ª pasada, sin cita de contrato); recheck no disponible | DEFECT (cita: «Esto solo descarta los que no pueden existir») — **EN DISPUTA** | S2 |
| E5a | `Fecha` `2026-13-99` en XML válido → `ValueError` pelado, no `BcuInvalido` | no completada (SyntaxError en su arnés; luego 402, 402 y 429 en los reintentos) | DEFECT (solo análisis del padre, con cita) | S2 |
| E5b | `TCC` `cuarenta` → `ValueError` pelado, no `BcuInvalido` | no completada (ídem) | DEFECT (solo análisis del padre, con cita) | S2 |
| E6 | `validar_rut(True)` → `('notacion_cientifica', None)`: texto con E sin dígitos, motivo engañoso | DEFECT | DEFECT | S2 |
| E4 | `es_ci_valida('12345672')` y `es_ci_valida('12340672')` ambas True (un dígito cambiado en 5, peso 6) | EXPECTED (propiedad del algoritmo oficial) | ídem | S4 |

Cierre de la verificación acotada (recheck): NO se completó. Tres rutas de delegación
fallaron en cadena sobre la misma misión — HTTP 402 (OpenCode Console, deepseek: saldo
insuficiente), HTTP 402 (OpenRouter, gpt-4o-mini: créditos agotados) y HTTP 429 (ruta free:
límite agotado, reset en ~22 h, tras 20 minutos de reintentos). Estado final: E1, E2 y E6
llevan veredicto independiente DEFECT; E5a/E5b quedan confirmados por ejecución del padre
(probe reproducible + `xfail(strict)` pineado) pendientes de una segunda opinión cuando
haya ruta disponible; E3 queda **en disputa** y es el único hallazgo donde el paso de
confirmación cambió el estado: el verificador independiente se negó a validar mi
clasificación. Ese desacuerdo es el resultado, no un defecto del proceso.

Lo que la verificación independiente YA ganó por sí sola: refutó mi primer juicio sobre E3
(sin cita de contrato no hay veredicto) y expuso que un verificador delegado se cae por
facturación de proveedor (HTTP 402) o por un error de sintaxis en SU arnés — la
infraestructura de verificación es tan falsable como el código bajo prueba.

## Resultados positivos

1. Las seis garantías derivadas de especificación se sostienen contra ~4.000 ejemplos
   generados: el mod 11 del RUT atrapa toda sustitución y toda transposición de adyacentes
   desiguales (verificado empíricamente, con la prueba algebraica de la ecuación
   `sum(d·w) + 10·dv ≡ 0 (mód 11)`); el parseo SOAP conserva fecha→valor exacto; el promedio
   es invariante al orden; los bordes del trimestre son exactos para los 401 años × 4
   trimestres.
2. Seis huecos de la suite previa, medidos: la suite vieja dejaba vivos seis mutantes que
   atacan garantías documentadas (dv resto 11, ancho +1, TCC≠TCV, solape de `leer_serie`,
   bordes de año, censurados al revés). Ninguno requiere línea nueva de código para matarse:
   era fuerza de aserción, no alcance.
3. Tres defectos confirmados independientemente (E1, E2, E6), uno de ellos (E2) con riesgo
   S1: un RUT de puros ceros que valida como «válido» es un falso positivo de identidad en
   cualquier pipeline que reporte `validar_rut`.
4. El patrón de trabajo es barato y reproducible: todo corre offline, sin red, en segundos;
   las mutaciones (21 × 2 suites) tardan 287,6 s en un laptop.

## Resultados negativos (y valen igual)

1. La iteración 0 de generadores NO encontró clases nuevas: los 5 contraejemplos del probe
   exploratorio previo fueron todo lo que apareció en ~3.600 ejemplos. La búsqueda aleatoria
   simple no exploró nada que el probe dirigido no hubiera visto ya.
2. La iteración 1 (una sola mejora dirigida: textos con E sin dígitos) encontró E6. La
   iteración 2 no tiene hipótesis nombrada de hueco: cortamos por el protocolo en vez de
   simular diligencia. Dato para Fase 4: a esta escala, la búsqueda sencilla bastó.
3. La cobertura de línea casi no se movió (76 % → 77 %). Las propiedades fortalecen
   aserciones sobre líneas ya cubiertas; quien use cobertura como objetivo habría
   descartado este trabajo por inútil — y habría perdido seis mutantes y tres defectos.
4. La infraestructura de verificación falló dos veces antes de producir veredictos: la ruta
   `fast`/deepseek se quedó sin créditos (HTTP 402, OpenCode Console) y el primer verificador
   en `general` rompió su propio one-liner. Contar con verificadores independientes exige
   presupuesto y arnés propio probado — es parte del costo real del método, no overhead
   accidental.
5. Mi juicio inicial sobre E3 no sobrevivió intacto la verificación independiente: el primer
   verificador lo rechazó (aunque sin cita de contrato). El paso de confirmación ganó su
   sueldo exactamente ahí: obligó a bajar el juicio a líneas de contrato específicas en
   vez de intuición.

## Lo que el experimento dice sobre la pregunta de investigación

¿Sirve un agente guiado por verificadores independientes? En esta escala, tres señales a
favor y una contra:

- A favor: los verificadores deterministas (oráculos de especificación + mutaciones
  deliberadas) convirtieron una suite «verde» en una suite medida (71 % → 100 %), y el
  `xfail(strict)` deja los defectos visibles sin romper CI — el defecto y su arreglos
  futuros quedan pineados en el mismo artifact.
- A favor: la iteración dirigida por hipótesis (una sola mejora de generador) rindió una
  clase nueva de contraejemplo; la iteración sin hipótesis se cortó por regla de protocolo
  pre-registrada en vez de derivar ritual.
- A favor: la verificación independiente del JUICIO (no solo del hecho) refutó una de mis
  clasificaciones y forzó citas de contrato. Ese es exactamente el mecanismo que la
  investigación quiere medir.
- En contra: cada capa de verificación sumó fragilidad operativa propia (402 de créditos,
  SyntaxError del verificador, PATH del background sin `uv`). El costo marginal del método
  no es cero y hay que presupuestarlo.

## Inventario de componentes reutilizables (Fase 0, entregable 1)

- uydatos: builder SOAP de `tests/test_bcu.py::_xml` (plantilla de respuesta BCU), patrón
  `_cruda`/`_escribir` de `tests/test_ose.py`, contrato `uydatos.errores.DatosInvalidos`
  (la familia que los consumidores atrapan), hermeticidad `tmp_path` de toda la suite,
  `procedencia.sello` (fuente+fecha+sha256), `calidad.py` (flags de series con semántica
  medida en `references/calidad-de-series.md`).
- mcp-uruguay (@3df0527, solo lectura): `scripts/humo.py` (llamadas de humo por stdio),
  `scripts/sonda.py` (respuestas con procedencia), `tests/test_robustez_s1_s3.py` (patrón de
  robustez por etapas). Rama ajena `research/evidence-skills-2026-11` (integridad publicada
  en `verificar.py`): relacionada, no duplicada.
- hermes-skills (@6814b46): `benchmarks/erp-trampas/{correr,puntuar}.py` y
  `benchmarks/work-bench/puntar.py` (scorers deterministas: tests ocultos, guard roto por
  mutación, idempotencia, anti-hardcode), `answer-evals-anchored-to-source/anchored_eval.py`
  (anclas literales), el preregistro de la poda A5 (`evals/runs/2026-11-18-poda-a5/`) como
  banda previa para Fase 2, y el CI que regenera tablas desde JSON crudo (el mecanismo de
  falsabilidad).
- Externo: ephyra (MIT) es el pariente industrial de este experimento (hill-climbing
  «autoresearch style» sobre generadores); skillsbench/Repo2RLEnv/harbor (Apache-2.0) como
  infraestructura de evaluación; leanprover/skills + lean-lsp-mcp (MIT) + lean-beam
  (Apache-2.0) para Fase 3. karpathy/autoresearch NO tiene licencia: leer y reimplementar,
  nunca copiar.

## Costes reales

- Gasto externo: USD 0 (sin 2O API, sin treg, sin datos pagos). La verificación humana por
  2O queda como opción no ejercida (~USD 0,50 por claim) para los reclamos de
  especificación (los algoritmos de RUT/cédula contra la normativa DGI) si se quiere una
  tercera capa.
- Delegación: 6 children (2 exploradores, 1 verificador 402 OpenCode, 1 verificador
  completo en OpenRouter, 1 recheck 402 OpenRouter, 1 recheck 429 ruta free con 20 minutos
  de reintentos). Las tres rutas de delegación de pago o free quedaron agotadas durante
  esta sesión; el propio proveedor sugiere `hermes fallback add` para un proveedor de
  respaldo.
- Cómputo local: línea base 5,2 s; suite de propiedades 2,9-4,0 s; mutaciones 287,6 s;
  cobertura ~35 s.

## Recomendación de continuidad (entregable 8)

- **Fase 1: CONTINUAR cerrada como está.** Los dos criterios de éxito del preregistro se
  superaron (3 defectos confirmados de ≥1 pedido; 6 mutantes solo-propiedades de ≥2 pedidos).
  El arreglo de E1/E2/E3/E5/E6 es decisión del dueño del repo; los `xfail(strict)` los
  dejan visibles y cualquier fix rompe la suite hasta que se revise el marcado.
- **Fase 2 (hermes-skills): continuar**, con dos correcciones de diseño que este experimento
  y el mapa de Fase 0 exigen: (a) partir de la banda medida de la poda A5, no de cero;
  (b) verificadores deterministas primero (anclas literales, work-bench), porque el 61 % de
  los criterios existentes es prosa con kappa 0,08 — evaluar variantes de skills con
  graders LLM sobre ese ruido no mide nada.
- **Fase 3 (Lean): viable** — las tres herramientas verificadas son Apache-2.0/MIT y
  LSP/MCP; presupuestar el elenco de Mathlib antes de empezar (descarga grande, fijar
  versiones).
- **Fase 4 (runner): postergada con conocimiento** — la búsqueda sencilla bastó a esta
  escala; el runner mínimo solo se justifica si Fase 2/3 muestran un cuello de botella de
  iteración que el trabajo manual no cierra. Además, la fragilidad operativa medida
  (créditos, PATH, arnés del verificador) aconseja no sumar autonomía sin supervisión.
- Riesgo operativo a vigilar: la ruta `fast`/deepseek de delegación quedó sin saldo
  (HTTP 402 en OpenCode Console). Recargar o fijar otra ruta por defecto antes de la
  próxima sesión con fan-out.
- Acción concreta de infraestructura sugerida por el propio proveedor tras el triple fallo:
  `hermes fallback add` con un proveedor de respaldo, y recarga de OpenRouter u OpenCode
  antes de Fase 2 (la verificación independiente consumió los créditos que había).
