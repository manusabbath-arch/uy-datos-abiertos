# Nota de origen en el sello

Objetivo: que cada sello pueda citar proveedor y licencia, como pide la Licencia de Datos Abiertos de Uruguay.
Rama: `feat/nota-de-origen`. Entrega: un PR por tarea. Tests: `uv run --with openpyxl --with xlrd --with-editable ".[test]" pytest -q`.

## Specs

- S1. El sello lleva `proveedor`, `licencia` y `licencia_url`. Valen lo que la fuente declara; `None` es «nadie lo leyó», nunca una licencia supuesta.
- S2. La licencia se lee de la fuente, por dataset y no por lector (`ursea` usa un dataset que publica ANCAP). `notspecified` se devuelve tal cual.
- S3. Los lectores que bajan del catálogo nacional pasan esos campos a su `sello()`.
- S4. Las fuentes que no pasan por el catálogo (BCU, INE, INUMET en vivo, CKAN propios de OSE e IM) quedan en `None` hasta medir sus términos una por una. (Supuesto: no heredan `odc-uy`.)
- S5. Marca de transformación en el sello cuando la cifra fue calculada. Sin diseñar; fuera de T1 y T2.

## Tasks

- [x] T1 (S1, S2) inline — `procedencia.sello` y `catalogo.origen`. RED: 10 tests fallando; GREEN: 1942 pasan. Test `red` contra el catálogo real pasa.
- [ ] T2 (S3) inline — pasar `catalogo.origen()` a los `sello()` de los lectores de tipo catálogo. Abierto: `sello()` hoy no sale a la red; decidir si el origen se lee al bajar y viaja con la copia.
- [ ] T3 (S4) — medir términos de uso de las fuentes fuera del catálogo.
- [ ] T4 (S5) — diseñar la marca de transformación.

## Log

- L1 (2026-12-18, usuario): «Sí, en ese orden» a «¿Cierro primero la rama de release y después arranco la nota de origen?».
- L2 (2026-12-18): medido con `package_show` sobre los 30 datasets de `fuentes.FUENTES`: todos `odc-uy`, todos con `organization.title`. Por eso la licencia se lee en vivo y no se copia al registro.
- L3 (2026-12-18): las claves nuevas del sello son aditivas; `como_linea` acepta un sello sin ellas.
