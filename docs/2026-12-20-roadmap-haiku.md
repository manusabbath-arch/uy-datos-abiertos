# Roadmap para delegar: tareas acotadas, verificables, de alto retorno

Fecha: 2026-12-20 (hora de Montevideo). Pensado para que un modelo chico (Haiku) implemente cada
tarea **sin decidir nada sobre los datos**: cada una copia un patrón que ya está en el repo, dice
qué archivos toca, qué no hacer y con qué comando se da por terminada.

## 0. Lo medido hoy, que justifica el orden

```sh
uv run --with-editable ".[test,hojas]" pytest -q        # 2056 passed, 70 deselected
uvx ruff check src tests demos                          # All checks passed!
uv run --with-editable . python -c "from uydatos import fuentes; print(len(fuentes.FUENTES))"   # 60
grep -c '^| `uydatos' README.md                         # 47 filas (incluye módulos offline)
grep -c '^REGISTRO' src/uydatos/*.py | grep -c ':1'     # 15 lectores ya migrados al registro
```

| Hallazgo | Cifra |
|---|---|
| Lectores en el manifiesto (`fuentes.FUENTES`) | **60** |
| El README dice | **«46 lectores»** |
| Lectores sin fila en `README.md` **ni** en `README.en.md` | **13**: `aliviaderos`, `arce_adjudicaciones`, `arroyos_montevideo`, `efluentes_im`, `limnigrafos`, `lluvia_montevideo`, `opp_fdi`, `ose_consumo`, `ose_reservas`, `playas_montevideo`, `polen`, `residuos_playas_im`, `tanques_im` |
| Lectores sin línea de base en `docs/fuentes.json` | **14**: los 13 de arriba + `presupuesto_montevideo` |
| Lectores todavía en las tablas centrales (sin migrar a `REGISTRO`) | **45** |
| Módulo de lector fuera del manifiesto | `espacios_culturales` (está en `__init__`, no en `FUENTES`) |

Lectura: **los lectores que entraron por el registro (desde el 17/12) no llegan solos al README ni
a la línea de base**. El monitoreo semanal (`verificar --baseline --falla-si-cambio`) no cubre a
14 de 60 lectores: si una de esas fuentes cambia de forma, el CI no avisa. Eso es lo de más
retorno, y es mecánico.

## 1. Reglas para quien implementa (pegar en el prompt de cada tarea)

1. Leer `CONTRIBUTING.md` y `docs/plantilla-lector.md` antes de tocar nada.
2. **No escribir ninguna cifra, trampa, fecha ni URL de memoria.** Todo texto sobre una fuente se
   copia del `REGISTRO`, del docstring del módulo o del `CHANGELOG.md`. Si no está escrito, la
   tarea se detiene y se reporta.
3. Una tarea = una rama = un PR chico. Commits `tipo(alcance): qué`, en castellano.
4. Terminar solo cuando pasan, sin tocar tests existentes:
   ```sh
   uvx ruff check src tests demos && uvx ruff format --check src tests demos
   uv run --with-editable ".[test,hojas]" pytest -q
   ```
5. Prohibido: marcar tests como `skip`/`xfail`, cambiar la versión del paquete, tocar
   `.github/workflows/publicar.yml`, agregar dependencias al paquete base.

---

## Fase 1 — Que el registro mantenga sincronizado lo que hoy se desincroniza (1–2 días)

### T1. Test que exige una fila del README por lector · **ROI: muy alto · riesgo: bajo**

- **Qué:** `tests/test_readme_lectores.py`. Para cada clave de `fuentes.FUENTES`, exige que
  `README.md` y `README.en.md` contengan `` `uydatos.<modulo>` `` en la tabla de módulos (el
  módulo es la parte antes del punto: `parlamento.asistencias` → `parlamento`). Exige además que
  el número de «**N lectores**» del encabezado coincida con la cantidad de módulos distintos de
  la tabla.
- **Patrón:** `tests/test_fuentes_manifiesto.py` (lee el manifiesto y lo cruza con archivos).
- **Hecho cuando:** el test nuevo **falla** en `main` listando los 13 faltantes (pegar la salida en
  el PR) y pasa después de T2.

### T2. Completar las 13 filas del README (es + en) · **ROI: alto · riesgo: bajo**

- **Qué:** una fila por lector faltante, con las columnas Módulo | Fuente | Qué trae | Trampa.
  `Trampa` = `fuentes.FUENTES["<lector>"]["trampa"]`, **textual** (sale del `REGISTRO` del módulo si
  ya está migrado, o de la tabla central de `fuentes.py` si no: `arce_adjudicaciones` y `opp_fdi`
  están en la tabla central). Se lee con
  `python -c "from uydatos import fuentes; print(fuentes.FUENTES['<lector>']['trampa'])"`. Fuente y qué trae: primera línea del
  docstring del módulo. En inglés, traducción fiel de lo mismo, sin agregar datos.
- Ubicar cada fila junto a los de su familia (los `*_im` y `*_montevideo` juntos, `ose_*` debajo
  de `ose`). Actualizar «46 lectores» al número que exige T1.
- **Hecho cuando:** pasa T1. Un humano revisa solo las traducciones.

### T3. Inventario del CLI y de `__init__` contra el manifiesto · **ROI: medio · riesgo: bajo**

- **Qué:** extender el test de T1 (o uno hermano) para que cada lector del manifiesto figure en la
  lista del docstring de `src/uydatos/__init__.py` y tenga al menos un ejemplo
  `python -m uydatos.<modulo>` en `docs/cli.md`; y al revés, que todo
  módulo listado en `__init__` como lector esté en el manifiesto o en una lista explícita
  `NO_LECTORES` (infraestructura: `red`, `registro`, `procedencia`, `hojas`…).
- **Caso conocido:** `espacios_culturales` está en `__init__` y no en `FUENTES`. **No** inventarle
  un `REGISTRO`: agregarlo a una lista `SIN_MANIFIESTO = {"espacios_culturales": "motivo pendiente"}`
  en el test y abrir un issue.
- **Hecho cuando:** el test pasa y el issue está abierto.

## Fase 2 — Que el monitoreo semanal vea a todos (1 día de trabajo + una corrida del CI)

### T4. Test: todo lector del manifiesto tiene línea de base o motivo · **ROI: muy alto · riesgo: bajo**

- **Qué:** en `tests/test_verificar.py`, un test que para cada lector de `fuentes.FUENTES` exige
  una entrada en `docs/fuentes.json["fuentes"]` **o** un motivo en `verificar.PENDIENTES`.
- **Hecho cuando:** falla en `main` con los 14 faltantes (pegar la salida en el PR).

### T5. Regenerar la línea de base de los 14 · **ROI: muy alto · riesgo: medio (necesita red)**

- **Qué:** correr `python -m uydatos.verificar <los 14 lectores> --salida hoy.json --destino
  /tmp/fuentes` (el CLI ya acepta lectores como argumentos posicionales) y fusionar sus entradas en
  `docs/fuentes.json` con un script de pocas líneas, sin tocar las otras 46.
- La red de una sesión local puede no alcanzar los hosts de la Intendencia. Si un lector no se
  puede bajar, **no** se escribe su entrada a mano: se corre el workflow `tests` por
  `workflow_dispatch`, se baja el artefacto `contrato-de-fuentes-*` y se toman las entradas de ahí.
- **Hecho cuando:** pasa T4; el diff de `docs/fuentes.json` solo **agrega** claves (comprobarlo
  con `python -c` y pegar la salida).

## Fase 3 — Terminar la migración al registro (lotes de 5, paralelizable)

### T6. Migrar lectores de las tablas centrales a su módulo · **ROI: alto · riesgo: bajo**

- **Por qué:** medido el 17/12, cada lector en las tablas centrales obliga a tocar 5 archivos
  compartidos, y dos PRs en paralelo chocan en los cinco. Quedan 45.
- **Qué, por lector:** mover su fila de `fuentes.FUENTES` a `REGISTRO` en su módulo, y su adaptador
  de `verificar.VERIFICAR` a `def verificar_fuente(d)` (o su motivo de `PENDIENTES` a
  `SIN_VERIFICAR`). **Mover, no reescribir**: el diff del contenido debe ser cero salvo
  indentación.
- **Patrón:** cualquiera de los 15 ya migrados (`polen.py` líneas ~559–580). El test
  `test_registro.py::test_unir_rechaza_un_lector_declarado_en_los_dos_lados` atrapa el olvido de
  borrar el original.
- **Lotes sugeridos** (un PR cada uno, sin dependencias entre sí salvo el orden de merge):
  1. offline: `rut`, `semanas`, `feriados`
  2. económicos: `bcu`, `ancap`, `ancap_ventas`, `ursea`, `indec`, `ibge`
  3. INE: `ine_ipc`, `ine_ims`, `ine_icc`, `ine_ech`, `censo`
  4. agro: `inia`, `inia_grilla`, `inac_hacienda`, `inale_leche`, `diea_tierra`
  5. agua y clima: `inumet`, `inumet_avisos`, `ina`, `dinagua`, `salto_grande`, `ose`
  6. Estado: `bps_valores`, `bps_observatorio`, `dgi_*`, `impo_*`
  7. cívicos: `parlamento*`, `elecciones`, `compras`, `arce_llamados`, `rupe`, `senaclaft_pep`, `sanciones`
  8. territoriales y catálogo: `limites`, `capas`, `ideuy`, `observatorio`, `mides`, `catalogo`
  9. restantes de la tabla central (agregado tras la Fase 3, con autorización de la persona): `hojas`,
     `opp_fdi`, `arce_adjudicaciones`. Son los únicos que quedaban en `fuentes.FUENTES` sin lote.
- **Hecho cuando:** pasa la suite y `python -m uydatos.fuentes estado --help` y
  `python -m uydatos.verificar --esquema docs/fuentes.json` dan la misma salida que en `main`
  (pegar el `diff` vacío en el PR).

## Fase 4 — Deuda chica con especificación ya escrita

### T7. Issue #36, la segunda mitad: bajada que se queda quieta · **ROI: medio · riesgo: medio**

- La carpeta como destino ya se rechaza (0.22.15). Falta: en `red.bajar`, un timeout **de
  lectura sin progreso** (no solo de conexión) y, si el servidor responde `Accept-Ranges: bytes`,
  reanudar con `Range` desde el `.parcial`.
- **Patrón de test:** `tests/test_red.py` (servidor local en un hilo). Tests: servidor que se
  detiene a la mitad → reintento reanuda y el sha256 final es el del archivo completo; servidor
  sin `Accept-Ranges` → reintento desde cero; servidor que no manda bytes por N segundos → error
  con motivo.
- **Hecho cuando:** los tests nuevos pasan y ningún test existente cambia.

## Fase 5 — Lectores nuevos: solo con medición previa (no delegar entero)

Los issues `dato-nuevo` son el trabajo de más valor visible, pero el valor del paquete está en
**medir** las trampas, y eso no se delega a ciegas. Partición propuesta:

| Paso | Quién |
|---|---|
| Bajar la fuente, contar filas, columnas, vacíos, repetidos, codificación; dejar los comandos y las cifras en `docs/AAAA-MM-DD-<fuente>.md` | Haiku, con el skill `nuevo-lector` y la regla 2 |
| Decidir qué es trampa y qué contrato rechaza | Humano u Opus, leyendo ese doc |
| Escribir lector, fixture y tests a partir del doc aprobado | Haiku |

Candidatos, de más a menos chicos: #110 (IPPN, ya tiene PR #112), #121 (MTOP, PR #122), #54 (UV),
#40 (aire), #86 (ciclovía).

## Lo que **no** se delega

- Elegir entre #98 y #117 (dos PRs que hacen lo mismo en `procedencia`): decisión de diseño.
- #116 (publicación con atestaciones): toca la cadena de publicación.
- Mover el pin del servidor MCP o publicar una versión.

## Orden y retorno

| # | Tarea | Esfuerzo | Retorno |
|---|---|---|---|
| T1+T2 | README sincronizado y con guarda | S | El README vuelve a decir la verdad y no se vuelve a atrasar |
| T4+T5 | Línea de base completa y con guarda | S + una corrida | El CI semanal pasa de 46 a 60 lectores vigilados |
| T6 | Migración al registro | 8 × S | Los lectores nuevos dejan de chocar entre sí |
| T3 | Inventario `__init__`/CLI | S | Cierra la última fuente de desincronización |
| T7 | Bajada reanudable | M | Cierra #36 |
| F5 | Lectores nuevos medidos | M c/u | Cobertura nueva, sin perder el rigor |
