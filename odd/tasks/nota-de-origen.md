# Nota de origen en el sello

Objetivo: que cada sello pueda citar proveedor y licencia, como pide la Licencia de Datos Abiertos de Uruguay.
Rama: `feat/nota-de-origen`. Entrega: un PR por tarea. Tests: `uv run --with openpyxl --with xlrd --with-editable ".[test]" pytest -q`.

## Specs

- S1. El sello lleva `proveedor`, `licencia` y `licencia_url`. Valen lo que la fuente declara; `None` es «nadie lo leyó», nunca una licencia supuesta.
- S2. La licencia se lee de la fuente, por dataset y no por lector (`ursea` usa un dataset que publica ANCAP). `notspecified` se devuelve tal cual.
- S3. Los lectores que bajan del catálogo nacional pasan esos campos a su `sello()`.
- S4. Las fuentes que no pasan por el catálogo (BCU, INE, INUMET en vivo, CKAN propio de IM) quedan en `None` hasta medir sus términos una por una. (Supuesto: no heredan `odc-uy`.) Los CKAN propios de OSE declaran licencia y se leen igual que el catálogo (L5).
- S5. Marca de transformación en el sello cuando la cifra fue calculada. Sin diseñar; fuera de T1 y T2.

## Tasks

- [x] T1 (S1, S2) inline — `procedencia.sello` y `catalogo.origen`. RED: 10 tests fallando; GREEN: 1942 pasan. Test `red` contra el catálogo real pasa. Commit `7bd817e`, PR #117.
- [x] T2 (S3) inline — trece lectores con `sello()` y CKAN suman `origen()` y `sello(..., origen=)`. RED: 28 fallando; GREEN: 1984 pasan. Commit `911e638`, PR #117.
- [x] T2b (S3) inline — diez lectores de catálogo suman `sello()` y `origen()`; `senaclaft_pep` y `rupe` (datastore, sin copia) solo `origen()`. RED: 37 fallando; GREEN: 2160 pasan, 3 saltados. Commit `1e6f1d9`, rama `feat/nota-de-origen-t2b`, apilada sobre PR #117.
- [x] T2c (S3) inline — `polen` y `arroyos_montevideo` (entraron desde main después de T2) suman `origen()` y `sello(..., origen=)`. RED: 4 fallando; GREEN: 85 pasan en `test_origen_lectores.py`.
- [ ] T3 (S4) — medir términos de uso de las fuentes fuera del catálogo. En curso: 29 lectores `url`, unos 20 publicadores; rama `feat/nota-de-origen-t3`.
- [ ] T4 (S5) — diseñar la marca de transformación.

## Log

- L1 (2026-12-18, usuario): «Sí, en ese orden» a «¿Cierro primero la rama de release y después arranco la nota de origen?».
- L2 (2026-12-18): medido con `package_show` sobre los 30 datasets de `fuentes.FUENTES`: todos `odc-uy`, todos con `organization.title`. Por eso la licencia se lee en vivo y no se copia al registro.
- L3 (2026-12-18): las claves nuevas del sello son aditivas; `como_linea` acepta un sello sin ellas.
- L4 (2026-12-18, usuario): «Sí, conectalos».
- L5 (2026-12-18): decisión: `sello()` recibe el origen por parámetro y no lo consulta solo, porque varios sellos prometen «con `url` no sale a la red». Medido: CKAN de OSE `dag-uy`; espacios culturales sin licencia. S4 se corrige: los CKAN propios de OSE sí declaran licencia y se leen igual.
- L6 (2026-12-21): S4 reescrita según L5. PR #117 (T1 y T2) abierto, CI verde en las seis combinaciones, sin revisión. Árbol limpio; lo sin seguimiento (`.atl/`, `.hermes/`, `reports/`, `research_notes/`) no es de esta rama. Siguiente: T2b.
- L7 (2026-12-21, usuario): «Sí, rama apilada». Decisión: los lectores que solo consultan el datastore no bajan archivo, así que no reciben sello de archivo; citan su origen con `origen()`. Los sellos nuevos no llevan `url` por defecto: la URL se resuelve al bajar y quien llama la pasa.
- L8 (2026-12-21, usuario): «Seguí con T3». Encontrado al listar: `polen` y `arroyos_montevideo` leen el catálogo y no tenían `origen()`; se cierran como T2c en la misma rama.
