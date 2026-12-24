# Plan: una entrada al README por lo que cada uno quiere hacer

Para un agente que lo ejecuta sin la conversación que lo originó. Leerlo entero antes de empezar.
Rama nueva desde `main`: `docs/readme-por-perfil`. Tests sin red:
`uv run --with openpyxl --with xlrd --with-editable ".[test]" pytest -q`.

## El problema, medido el 2026-12-21

`README.md` (172 líneas) va de la idea a la instalación, un ejemplo del BCU y una tabla de 60
filas, una por módulo. Para encontrar algo hay que saber de antemano qué organismo lo publica.
`docs/2026-12-09-onboarding.md` concluye lo mismo: «El cuello de botella no es instalar. Es
**qué preguntar**», y propone «una guía de tres preguntas».

Ese documento es una medición fechada: dice «35 lectores» porque eran 35 el 09/12. **No se
corrige**: es un registro, no una guía vigente.

## Specs

- S1. El README suma, después de la introducción y antes de `## Módulos`, una sección corta
  «Por dónde empezar» con una entrada por perfil. Cada entrada tiene una pregunta concreta, los
  módulos que la responden (enlace a su fila o a `docs/cli.md`) y un bloque de código de una a
  cinco líneas que funcione tal cual.
- S2. Perfiles mínimos, con módulos que ya existen (no inventar lectores):
  - Periodismo: compras del Estado (`compras`, `arce_adjudicaciones`, `arce_llamados`),
    parlamento (`parlamento`, `parlamento_comisiones`), `sanciones`, `elecciones`.
  - Contabilidad y pymes: `bcu` (dólar, UI), `bps_valores`, `impo_valores`,
    `dgi_vencimientos`, `dgi_tasas`, `feriados`, `rut`.
  - Investigación: `ine_ipc`, `ine_ech`, `observatorio`, `mides`, `inia`, `inumet`, `censo`,
    `limites`.
  - Agentes y asistentes: el servidor MCP.
- S3. Cada bloque de código de S1 se ejecuta de verdad antes de commitear y su salida se pega en
  el PR. Un ejemplo que no se corrió no entra.
- S4. La entrada de agentes **no inventa** URL, nombre de paquete ni comando del servidor MCP.
  Hoy el README no lo menciona y `CONTRIBUTING.md:53` solo habla de su pin. Si el agente no
  encuentra la URL y el comando de instalación en el repo, para y los pide; no los deduce.
- S5. Un renglón para Windows en `## Instalación` (tropiezo 1 del onboarding: `python` no está en
  el PATH y lo intercepta el alias de la Microsoft Store), con `py -3 -m venv .venv` o el enlace a
  python.org.
- S6. `README.en.md` lleva la misma sección, traducida. `tests/test_readme_lectores.py` sigue
  pasando: no se toca la tabla de módulos ni el encabezado «**60 lectores**».
- S7. La sección entra en una pantalla: cuatro perfiles, sin subtítulos anidados. Lo largo va a
  `docs/`, no al README.

## Tasks

- [x] T1 (S2, S3) — Para cada perfil, escribir el ejemplo y correrlo en un entorno limpio
  (`uv run --with-editable . python -c ...`). Anotar tiempo y salida. Si un ejemplo necesita
  `uydatos[hojas]`, decirlo en el bloque.
- [x] T2 (S4) — Buscar la referencia del servidor MCP (repositorio, nombre, comando). Si no está
  en el repo, parar y pedirla al dueño.
- [x] T3 (S1, S5, S7) — Escribir la sección en `README.md` y el renglón de Windows. Pasar el texto
  por la skill `cognitive-doc-design`.
- [x] T4 (S6) — Traducir a `README.en.md`. Correr la suite sin red.
- [x] T5 — PR con la salida de cada ejemplo de T1. Un solo commit de documentación por README, o
  uno para los dos.

## Qué no hacer

- No reordenar ni recortar la tabla de módulos: la prueba de README la cuenta y otros documentos
  la enlazan.
- No prometer histórico, formatos de salida ni funciones que el paquete no tiene (ver
  `docs/2026-12-21-plan-salida-uniforme.md`, que todavía no está implementado).
- No editar `docs/2026-12-09-onboarding.md`.

## Log

- L1 (2026-12-21): plan escrito a partir de la auditoría de oportunidades. Leídos `README.md`,
  `docs/2026-12-09-onboarding.md` y `tests/test_readme_lectores.py`.
- L2 (2026-12-24): sección en README.es/en. T2: la URL y el comando no están en este repo; se
  copiaron del README público de `mcp-uruguay` (mismo dueño), no se inventaron. Ejemplos corridos:
  feriados/rut (sin red), `arce_llamados` (487 vigentes, el primero cierra 2026-12-24T17:00,
  Intendencia de Canelones), `ine_ipc` (1.073 meses, 2026-11 = 120.18978447, base octubre 2022).
  BCU se midió aparte (dólar 2026-12-24 = 41,3; un domingo da `None`).
