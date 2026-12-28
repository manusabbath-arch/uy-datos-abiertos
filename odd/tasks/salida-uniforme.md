# Salida uniforme en CSV y JSON

Objetivo: que la salida de un lector se abra directo en pandas, R o Excel, con columnas declaradas.
Plan y specs (S1 a S6): `docs/2026-12-21-plan-salida-uniforme.md`. Entrega: un PR por tarea.

## Decisiones

- **Forma larga** (el dueño, 28/12/2026): toda serie sale como `fecha`, `serie`, `valor`, tenga una serie o veinte.
- Tipo `mes` (`AAAA-MM`), que el plan no listaba: `bcu serie` y `ine_ipc` son mensuales, y ponerles un día sería inventarlo.
- Una columna `float` acepta un entero y lo escribe como vino. `NaN` e infinito se rechazan.

## Tasks

- [x] T1 (S1, S2) — `uydatos/salida.py`. RED: el módulo no existía; GREEN: 28 tests.
- [x] T2 (S3, S4) — `--formato` y `--sello` en `bcu`, con los días del promedio como segunda serie. RED: 8 fallando; GREEN: 8.
- [x] T3 (S5) — `ine_ipc`, `feriados`, `compras` e `inumet`; `MIGRADOS` en `tests/test_salida_cli.py`. `feriados` no tenía
  línea de comandos: se agrega `anio`. RED: 38 fallando; GREEN: 46.
- [x] T4 (S6) — `docs/cli.md`, README (es/en) y `CHANGELOG.md`.
- [x] T5 — `docs/plantilla-lector.md`, y un issue por la skill `nuevo-lector`.

## Lo que sigue

Los demás lectores con línea de comandos, de a tandas. `bcu` no tiene `sello()`: lee un directorio con un archivo por
mes, y el sello es de un archivo.
