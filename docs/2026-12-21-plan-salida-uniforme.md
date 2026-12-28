# Plan: salida uniforme en CSV y JSON, con esquema declarado

Para un agente que lo ejecuta sin la conversación que lo originó. Leerlo entero antes de empezar.
Es una tarea grande: se lleva con documento ODD (`odd/tasks/salida-uniforme.md`) creado a partir de
este plan, y un PR por tarea. Rama base nueva desde `main`: `feat/salida-uniforme`. Tests sin red:
`uv run --with openpyxl --with xlrd --with-editable ".[test]" pytest -q`.

## El problema, medido el 2026-12-21

- Cada lector tiene su propia API y su propia salida de línea de comandos. Hay 62 módulos con
  `argparse` y 313 llamadas a `print` en `src/uydatos/`. `registro.py` lo dice explícitamente: «No
  es una interfaz común de lectura».
- La salida de texto no se puede abrir directo en pandas, Excel o R. Ejemplo,
  `python -m uydatos.bcu serie`: una línea de comentario (`# Dólar (2225): ...`), después
  `mes;promedio;dias` y las filas con `;`. El encabezado que pedía el tropiezo 3 del onboarding ya
  está; lo que falta es un formato estándar.
- Lo que ya existe y se reutiliza: `registro.forma(filas)` para listas de filas y
  `registro.serie(valores)` para series `{fecha: valor}`, que ya definen las dos formas que
  devuelven los lectores; `procedencia.sello()` y `procedencia.como_linea()` para la procedencia.

## Specs

- S1. Un módulo nuevo, `uydatos.salida`, con una función que lleva las dos formas existentes
  (lista de filas y serie `{fecha: valor}`) a una tabla con **columnas declaradas**: nombre y tipo
  (`str`, `int`, `float`, `date`, `datetime`, `bool`). Una fila que no cumple su esquema se
  rechaza con `DatosInvalidos` y el motivo; no se convierte ni se completa. `None` sale como vacío
  en CSV y `null` en JSON, nunca como cero.
- S2. Dos formatos: CSV (RFC 4180, coma, UTF-8, una sola línea de encabezado, **sin líneas de
  comentario**) y JSON (`{"columnas": [...], "filas": [...], "sello": {...}}`). Las fechas en ISO
  8601.
- S3. La procedencia no se pierde: en JSON va en `sello`; en CSV, con `--sello ARCHIVO`, se
  escribe un JSON aparte con el sello. Si el lector no tiene `sello()`, el campo es `null` y se
  dice, no se inventa.
- S4. En la CLI, `--formato {texto,csv,json}` en los subcomandos de lectura de los lectores
  migrados. **El valor por omisión es `texto`, la salida de hoy sin cambios**: otros programas (por
  ejemplo el servidor MCP, que fija una versión del paquete) pueden estar leyéndola.
- S5. Migración incremental, no un cambio de una vez a los 60 lectores. Un test sin red lista
  qué lectores ya aceptan `--formato` y comprueba que su CSV se lee con `csv.DictReader` y su JSON
  con `json.loads` dando las columnas declaradas. Primer tramo: `bcu`, `ine_ipc`, `feriados`,
  `compras` e `inumet` (una serie, un índice, un calendario, una tabla grande y una serie por
  estación).
- S6. `docs/cli.md` documenta `--formato` y `--sello` con un ejemplo por formato; el README lo
  menciona en una línea en `## Uso`.

## Decisiones abiertas (preguntarle al dueño antes de T2)

- **Forma larga para series múltiples.** `python-bcb` agregó `tidy=True`: una tabla larga con
  columnas fijas (`fecha`, `serie`, `valor`). Sirve para `bcu` con varias monedas o `inumet` con
  varias estaciones. Propuesta: que las series por estación o moneda salgan siempre en forma larga.
  Confirmar antes de implementar.
- **¿Una función de lectura común en Python** (además de la CLI), del tipo
  `uydatos.salida.tabla(lector, ...)`? Este plan no la incluye: obligaría a unificar las APIs de
  60 lectores. Si se quiere, es otro plan.

## Tasks

- [x] T1 (S1, S2) — `uydatos/salida.py` con el esquema, la validación y los dos escritores. RED
  primero: tests sin red para una serie, una lista de filas, un `None`, un tipo que no cumple el
  esquema (se rechaza) y una fecha. Sin dependencias nuevas: el paquete base no tiene ninguna.
- [x] T2 (S3, S4) — `--formato` y `--sello` en `bcu` como patrón. Un test que compara la salida
  `texto` contra la de antes del cambio (igual byte a byte) y otro que lee el CSV y el JSON.
- [x] T3 (S5) — Los otros cuatro lectores del primer tramo, siguiendo el patrón de `bcu`, y el
  test que lista los migrados.
- [x] T4 (S6) — `docs/cli.md`, la línea del README y la entrada del `CHANGELOG.md`.
- [x] T5 — Una plantilla en `docs/plantilla-lector.md` para que un lector nuevo nazca con
  `--formato`, y la skill `nuevo-lector` al tanto (sin editarla sin pedido: abrir un issue).

## Qué no hacer

- No cambiar la salida por omisión de ningún lector.
- No agregar pandas, pyarrow ni Frictionless como dependencias.
- No tocar las funciones de lectura de los módulos: la salida uniforme se arma **encima** de lo
  que ya devuelven.

## Log

- L1 (2026-12-21): plan escrito a partir de la auditoría de oportunidades. Leídos
  `src/uydatos/__main__.py`, `src/uydatos/registro.py`, `src/uydatos/bcu.py` (CLI) y
  `docs/2026-12-09-onboarding.md`.
- L2 (2026-12-28): T1 a T5 hechas; el dueño eligió la forma larga. Seguimiento en `odd/tasks/salida-uniforme.md`.
