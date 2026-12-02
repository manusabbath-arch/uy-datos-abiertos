# UYDataFuzz — Fase 1 del experimento «agentes guiados por verificadores»

Rama: `exp/uydatafuzz` @ 87aa625 (base: `origin/main`). Worktree propio:
`.claude/worktrees/uydatafuzz` (el checkout compartido quedó en la rama docs de otra sesión).
Estrategia de entrega: ask-on-risk. Runner de la suite:
`uv run --python 3.13 --with pytest --with openpyxl --with xlrd --with hypothesis --with-editable . pytest -q`
Verificadores: propiedades Hypothesis (oráculos derivados de especificación) + mutaciones
deliberadas (`exp/uydatafuzz/mutar.py`) + confirmación independiente delegada (T5).

## Specs

- S1: «Prioriza uydatos. Selecciona tres módulos, preferentemente RUT, BCU y OSE, salvo que la
  inspección justifique otros.» → confirmado: `src/uydatos/rut.py` (114 líneas), `bcu.py` (236),
  `ose.py` (427) existen y son los elegidos.
- S2: «Ejecuta la suite actual y registra una línea base.»
- S3: «Define propiedades basadas en especificaciones y semántica verificables.»
- S4: «Crea controles negativos y mutaciones deliberadas.»
- S5: «Implementa generadores iniciales con Hypothesis.»
- S6: «Permite iteraciones controladas de mejora de generadores.»
- S7: «Mantén los oráculos y verificadores fuera del alcance del agente evaluado.»
- S8: «Registra contraejemplos mínimos, cobertura y mutation score.»
- S9: «Confirma independientemente cualquier defecto nuevo.»
- S10: «Incorpora únicamente pruebas de regresión útiles.»
- S11: «Hypothesis debe ser una dependencia de desarrollo, no de producción.»
- S12: «No utilices cobertura como único objetivo. No confundas fallos esperados ante entradas
  inválidas con bugs.»

Restricciones heredadas: presupuesto máx USD 30 (gasto externo hasta ahora: 0); trabajo en rama
experimental; no alterar evaluadores para mejorar resultados; registrar intentos fallidos;
diferenciar hecho observado / hipótesis / resultado simulado.

## Tasks

| ID | Specs | Ruta | Estado |
|----|-------|------|--------|
| T1 | S1-S2 | inline | HECHO: línea base 607 passed, 39 deselected (marker `red`), 3.02 s @ 87aa625 |
| T2 | S3-S5 | inline | HECHO: 36 pruebas de propiedades (31 verdes + 5 `xfail(strict)` = E1, E2, E3, E5a, E5b); ruff check + format verdes |
| T3 | S4,S8 | inline | HECHO: score vieja 15/21 (71 %), completa 21/21 (100 %), 6 solo-propiedades (R2, R5, B1, B6, O4, O5), 287,6 s, src restaurado limpio |
| T4 | S6 | inline | HECHO: iteración 1 encontró E6 (texto con E sin dígitos → motivo engañoso); sin hipótesis nombrada para la iteración 2 → corte por protocolo |
| T5 | S9 | delegated | HECHO Y CERRADO: los 6 defectos con veredicto independiente — panel de 3 jueces (claude/sonnet, codex, glm-5.3-flash, rutas CLI del dueño) confirmó E5a/E5b y resolvió E3 3-1 como DEFECT; E4 no-bug unánime |
| T6 | S10 | inline | HECHO: 37 pruebas (31 verdes + 6 xfail strict) commiteadas en b4c152c; infra en 7f0d463 |
| T7 | S8,S12 | inline | HECHO: informe crítico + recomendación en `exp/uydatafuzz/informe.md` |

## Log

L1 (2026-11-29, usuario, verbatim): «Comienza por la fase 0 y el experimento UYDataFuzz.
Prioriza ejecución y evidencia sobre planificación adicional.» Más las reglas de Fase 1 citadas
en S1-S12 y: «Mantén los oráculos y verificadores fuera del alcance del agente evaluado»,
«No utilices cobertura como único objetivo. No confundas fallos esperados ante entradas
inválidas con bugs».

L2 (Fase 0, hechos observados):
- mcp-uruguay @ 3df0527, main sucio con trabajo ajeno en curso (fixtures/tests staged) → solo
  lectura; el repo aporta controles reutilizables (`scripts/humo.py`, `scripts/sonda.py`,
  `test_robustez_s1_s3.py`).
- hermes-skills @ 6814b46 (main local ahead 8, otra sesión viva) → inventario delegado (child).
- uy-datos-abiertos: checkout compartido en `docs/necesidades-y-referencias` (ajeno); creado
  worktree propio desde `origin/main` (87aa625). Existe rama remota ajena
  `research/evidence-skills-2026-11` (integridad publicada: `verificar.py` + tests) → no
  duplica el fuzzing, registrada como trabajo relacionado.
- Referencias externas: verificación delegada (child), pendiente al escribir esta entrada.
- Componentes reutilizables identificados: builder XML SOAP de `tests/test_bcu.py` (`_xml`),
  patrón `_cruda`/`_escribir` de `tests/test_ose.py`, contrato `DatosInvalidos` de
  `uydatos.errores`, hermeticidad `tmp_path` en toda la suite, `procedencia.sello`, `calidad.py`.

L3 (T1, hecho observado): línea base @ 87aa625, rama `exp/uydatafuzz`:
`607 passed, 39 deselected in 3.02s` (los 39 son el marker `red`, red real, excluidos por
`addopts`). Primer arranque de uv incluyó la creación del venv: 5,2 s de pared.

L4 (probe exploratorio, hechos observados, script en scratch, no en el repo):
- E1 `normalizar(0.5, 12) == ('000000000005', None)`: float no entero, el punto se borra y los
  dígitos de la fracción se pegan a los del entero.
- E2 `validar_rut('00')` devuelve `('valido', un RUT de puros ceros)`: solo `""`, `0` y `"0"` caen en
  `vacio_o_cero`; `00`, `-0`, `0,0` fabrican un RUT de puros ceros que VALIDA.
- E3 `validar_rut(-12345678919) == ('dv_ok_estructura_rara', '012345678919')`: el guion es
  separador de presentación y también signo; el negativo valida como su valor absoluto.
- E4 una cédula de ejemplo y su mutación (un dígito cambiado en 5 en la posición de peso 6)
  son ambas True: eso no altera `(d×peso) % 10`. Debilidad del algoritmo de cédula
  oficial (mod 10 por producto), NO del código → control negativo: la propiedad
  «una sustitución invalida» es falsa para cédula y verdadera para RUT (mod 11 con pesos
  distintos: |Δ|·peso < 99 y 11 no divide el producto salvo Δ=0).
- E5 `leer_crudo` con `Fecha` ilegible (`2026-13-99`) o `TCC` no numérico lanza `ValueError`
  pelado en vez de `BcuInvalido` (`DatosInvalidos`): el contrato «rechazar con motivo» se
  rompe; un consumidor que atrape `DatosInvalidos` (mcp-uruguay lo hace) recibe un crash sin
  contexto de archivo.
- Cobertura existente verificada ausente: TCC≠TCV rechazado por el código pero sin test;
  solape de `leer_serie` rechazado por el código pero sin test.

L5 (T2, hechos observados): las 36 pruebas de propiedades corren en 2,9-3,6 s:
31 passed + 5 xfailed. Los 5 xfail son exactamente los defectos del probe (ninguno nuevo
apareció en ~3.600 ejemplos de la primera pasada): la suite de propiedades es verde donde
el código cumple su especificación y roja-pineada donde no. Hipótesis quedó en extras
`test` (nunca producción) + uv.lock; `.hypothesis/` al .gitignore; las tres líneas de
pytest en CI (tests matrix, `pytest -m red` que igual colecta los archivos, y el gate de
publicar) llevan `--with hypothesis` — sin eso, CI rompería por ImportError en la
colecta. Estadísticas de la campaña: `exp/uydatafuzz/resultados/estadisticas-campana.txt`.

L6 (arnés): `exp/uydatafuzz/mutar.py` aplica 21 mutaciones deliberadas (una por corrida,
restaura el archivo y verifica con git que src/ quedó limpio) y corre contra cada mutante
la suite vieja y la completa. Reglas del arnés tomadas de las skills cargadas: un mutante
solo cuenta como muerto si la suite falla (exit != 0); el xfail strict convierte un
«arreglo accidental» del mutante en muerte legítima (XPASS rompe la suite).

L7 (Fase 0 completa, hechos observados — child de referencias + spot check del padre +
child mapper de hermes-skills):
- Referencias externas: las 17 existen, ninguna fabricada, ningún link muerto. Licencias:
  ephyra MIT (repo Rust, Datadog; hill-climbing «autoresearch style» sobre generadores —
  el mismo paradigma de este experimento) + paper CC BY 4.0; SkillDiff MIT; skydiscover,
  skillsbench, Repo2RLEnv, harbor, leanprover/skills, lean-beam Apache-2.0; lean-lsp-mcp
  MIT. NO reutilizables: karpathy/autoresearch (existe, 100k+ estrellas, SIN licencia:
  leer y reimplementar, nunca copiar) y lefttosolve.com (servicio vivo sin licencia, solo
  fuente de datos). Spot check del padre sobre ephyra y autoresearch confirmó al child.
- hermes-skills @6814b46: ANTECEDENTE CRÍTICO para Fase 2 — `evals/runs/2026-11-18-poda-a5/`
  ya corrió la compresión de 3 skills (5.512→3.697 palabras) con preregistro propio y una
  skill revertida por −3 criterios: Fase 2 reutiliza esa banda medida, no la re-deriva.
  Reglas de EVALS.md citadas: preregistrar antes de medir (:309), `--tope-usd` obligatorio
  y nunca programado (:314, `evals/ronda.py:3`), «un delta de 1-2 criterios en un juego de
  14-29 no es señal» (:837), «Fase 2.1 no se construye para criterios en prosa» (:809-811).
  Verificadores deterministas existentes: `benchmarks/erp-trampas/{correr,puntuar}.py`,
  `benchmarks/work-bench/puntar.py` (tests ocultos, guard roto por mutación, idempotencia,
  anti-hardcode), `answer-evals-anchored-to-source` con `anchored_eval.py`. Flags contra
  «determinista y falsable»: 61 % de los 475 criterios se decide en prosa, 11 % con ancla
  literal; grader ciego vs dueño kappa 0,08 (55 % de acuerdo, :864-869); el arnés simula
  efectos de skill (PowerShell en la allowlist movió +0/+1/+0 → +4/+2/+1, :1133). El CI
  regenera cada tabla publicada desde el JSON crudo con `diff -u`: eso hace falsable a
  EVALS.md. Candidatas Fase 2: `unattended-run-verification` (254 líneas, especializada,
  34 tests propios), `designing-mechanical-guards` (423, reglas de incidentes),
  `answer-evals-anchored-to-source` (156, método genérico con scorer determinista).
- Incidente del arnés propio: el proceso background hereda un PATH sin `uv` (vive en
  `/home/mamba/.hermes/bin/uv`); la primera corrida murió con exit 127 sin aplicar ningún
  mutante (src verificado limpio). Relanzado con `PATH` explícito.

L8 (T3+T4, hechos medidos):
- Mutaciones: 21/21 muertos por la suite completa (score 100 %); la suite vieja sola mataba
  15/21 (71 %). Seis mutantes sobrevivían a la suite vieja y solo murieron con las
  propiedades: R2 (dv resto 11→1: la suite vieja nunca ejercita un prefijo de puros ceros),
  R5 (ancho tolera un dígito de más: `mas_de_N_digitos` sin test), B1 (TCC≠TCV aceptado),
  B6 (solape entre archivos en `leer_serie`), O4 (bordes de años flojos: 1999/2101 sin test),
  O5 (censurados contando el signo al revés). Duración total 287,6 s; src/ restaurado
  limpio (verificado con git). Crudo: `resultados/mutaciones.json`.
- Cobertura de línea de los tres módulos: vieja 359 sentencias, 87 sin cubrir (76 %);
  completa 82 sin cubrir (77 %). La cobertura casi no se movió mientras el mutation score
  saltó 71 %→100 %: evidencia empírica de S12 (la cobertura no mide la fuerza del test).
  Crudos: `resultados/cobertura-{vieja,completa}.{json,txt}`.
- Iteración 1 de generadores (T4): nueva estrategia (textos con E sin dígitos + booleanos)
  encontró una clase nueva, E6: el chequeo de la E corre antes del del dígito, así que
  `validar_rut(True)` y `normalizar('VERDADERO')` reportan `notacion_cientifica` — motivo
  engañoso (confirmado por ejecución). Pineado como sexta propiedad `xfail(strict)`.
  Para la iteración 2 no hay hipótesis nombrada de hueco: correrla sería movimiento sin
  falsabilidad → corte por el protocolo. La búsqueda sencilla bastó a esta escala (dato
  para la pregunta de Fase 4).
- Commits de unidad de trabajo: 7f0d463 (infra: hypothesis extra test + 3 líneas CI +
  .gitignore) y b4c152c (37 pruebas + CHANGELOG con los números medidos).

L9 (T5+T7, cierre de la verificación):
- Verificador independiente (gpt-4o-mini vía OpenRouter, 31 s): ejecutó los probes con
  salidas idénticas a las mías y juzgó E1 DEFECT/S2, E2 DEFECT/S1, E6 DEFECT/S2, E4
  EXPECTED (propiedad del algoritmo oficial). No pudo ejecutar E5a/E5b (SyntaxError en SU
  one-liner) y refutó E3 como EXPECTED sin cita de contrato.
- Recheck acotado (probe pre-escrito + las dos líneas de contrato de E3 en la mesa):
  falló tres veces por infraestructura — 402 OpenCode Console (saldo), 402 OpenRouter
  (créditos), 429 ruta free (límite, reset ~22 h, 20 min de reintentos). Sin desempate
  disponible hoy.
- Estado final de los 7 hallazgos: E1/E2/E6 DEFECT con veredicto independiente; E5a/E5b
  DEFECT por análisis del padre (ejecución determinística + xfail) pendientes de segunda
  opinión; E3 EN DISPUTA (padre cita «Esto solo descarta los que no pueden existir»,
  verificador prefirió la lectura del guion como separador — decisión final del dueño);
  E4 control negativo confirmado (debilidad del algoritmo de cédula, no del código).
- El paso S9 ganó su sueldo: no solo confirmó 3 defectos — refutó 1 de mis 5 juicios y
  dejó la refutación documentada. La verificación independiente es un filtro real, no un
  trámite. Y su costo operativo quedó medido: 3 rutas agotadas, `hermes fallback add`
  sugerido por el propio proveedor.
- Informe crítico: `exp/uydatafuzz/informe.md` (veredictos, resultados positivos y
  negativos, inventario de reutilizables, costes reales, recomendación de continuidad).

L10 (hecho observado, la guarda del repo cazó al verificador):
- El corrido final post-commit falló en `test_privacidad.py`: mis docs y un test llevaban
  dos literales con dígito verificador válido (`'0'×12`, el propio contraejemplo E2, y la
  cédula mutada de E4). La suite mutacional no lo vio porque esos archivos aún no estaban
  versionados: **el dominio de la guarda crece en el commit**, así que el corrido que vale
  es el de después de commitear. Y que `es_rut_valido('0'×12)` dé True para la guarda es el
  defecto E2 confirmado por el mecanismo de otro.
- Arreglo sin tocar la guarda (los PERMITIDOS son decisión del dueño): el test E4 construye
  la mutación por la regla documentada (`base[:4] + str((int(base[4]) - 5) % 10) + base[5:]`)
  en vez de versionar el literal, y los docs describen los valores sin citarlos. Verificado:
  638 passed + 6 xfailed, guarda incluida.

L11 (ronda 2 de la verificación, panel de 3 jueces — el dueño habilitó las rutas CLI):
- Con claude/sonnet, codex y glm-5.3-flash como jueces independientes (citas de contrato +
  salida del probe, sin ver mis conclusiones): E5a/E5b DEFECT S2 ×3, E3 DEFECT S2 ×3, E4
  EXPECTED S4 ×3. E3 queda resuelto **3-1**: la disidencia de la 1.ª ronda no citó línea
  de contrato; los tres del panel citaron la línea de propósito y ninguno encontró
  decisiva la lectura del guion como separador.
- Aportes del panel más allá del veredicto: `DatosInvalidos` hereda de `ValueError` y no
  al revés (`errores.py:16`) — `except DatosInvalidos` no atrapa el pelado, mecanismo fino
  de E5; la colisión de E4 generaliza a todo peso par con diferencia de 5 (2, 8 y 4 además
  del 6); la lista cerrada de motivos de `normalizar()` no tiene ninguno para negativo.
- Fase 1 queda con los 6 defectos confirmados independientemente y el control E4 unánime.



