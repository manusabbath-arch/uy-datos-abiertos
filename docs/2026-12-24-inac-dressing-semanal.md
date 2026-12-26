# Serie semanal de faena y dressing de INAC: medición del 24/12/2026

Lector nuevo: `uydatos.inac_dressing_semanal`. Página:
<https://www.inac.uy/innovaportal/v/5539/37/innova.bs/faena>.

## Archivo

- URL: `https://www.inac.uy/innovaportal/file/14989/1/serie-semanal-de-dressing.xlsx`
  (HTTP 200; la página trae un solo enlace a ese nombre).
- Medido el 24/12/2026 (hora de Montevideo): **3.449.100 bytes**, sha256
  `85ae5002c5bb9bd638bc52ca43fe633e501c8612e56e84fb8cc561d016ef5bc6`. Se reescribe semanalmente
  en la misma URL.
- XLSX de dos hojas:

| hoja | filas | columnas | qué es |
|---|---:|---:|---|
| `Grafico` | 69 | 6 | pivote viejo solo de Novillos, 2013-09-28 a 2014-11-15 y una fila `Total general`; no se usa |
| `DCP3 BDD` | 32.033 | 15 | la tabla: filas 1–6 de título/institución, cabecera en la fila 7 y datos en 8–32.033 |

- **32.026 filas de datos** en `DCP3 BDD`, **689 semanas seguidas** del sábado 2013-09-28 al
  sábado 2026-12-05, con `Novillos` (15.617 filas) y `Vacas` (16.408).
- Tras descartar dos pares de filas idénticas quedan **32.024 filas únicas**: 1.377 filas `TOTAL`
  y 30.647 de establecimiento; 31 establecimientos distintos más `TOTAL`/`Total`.
- Tiempo y memoria medidos en este entorno: `hojas.leer` pide **314 MB** de pico; leer solo
  `DCP3 BDD` con el motor de `hojas` en `read_only` baja el pico a **58–99 MB** (entre 1,7 s y
  6,9 s según la carga del contenedor). El lector usa la segunda vía, como `ine_ech`.

## Columnas de `DCP3 BDD` (15)

| # | columna | uso en el lector |
|---:|---|---|
| 1 | `Ini` | ignorada (687 filas no son `Fin − 6` días; una dice `|`) |
| 2 | `Fin` | `semana` (sábado, `AAAA-MM-DD`); se exige fecha y sábado |
| 3 | `Semana` | ignorada (fórmula `WEEKNUM` o valor fijo, no es el año-semana ISO) |
| 4 | `Año` | ignorada |
| 5 | `Trimestre` | ignorada |
| 6 | `Mes` | ignorada |
| 7 | `Categoria` | `categoria` (`Novillos` o `Vacas`; otra rechaza el archivo) |
| 8 | `Establecimiento` | `establecimiento` (`Total`/`TOTAL` se normaliza a `TOTAL`) |
| 9 | `Cabezas` | `cabezas`, entero `(0, 10.000.000]` |
| 10 | `Peso en pie` | `peso_en_pie`, kg `(0, 2000)` |
| 11 | `Peso en 3ra` | `peso_en_3ra`, kg `(0, 2000)` |
| 12 | `Peso en 4ta` | `peso_en_4ta`, kg `(0, 2000)` |
| 13 | `Rendimiento 3ra` | `rendimiento_3ra`, fracción, **sin rango** |
| 14 | `Rendimiento 4ta` | `rendimiento_4ta`, fracción, **sin rango** |
| 15 | `Dressing` | `dressing`, brecha negativa, **sin rango** |

`leer()` devuelve 10 claves: `semana`, `categoria`, `establecimiento`, `cabezas`, `peso_en_pie`,
`peso_en_3ra`, `peso_en_4ta`, `rendimiento_3ra`, `rendimiento_4ta`, `dressing`. Los rangos medidos
son cabezas 1–29.378; peso en pie 370–965; en 3ra 165–586; en 4ta 158–538. No hay celdas vacías en
las 480.390 celdas de datos; un vacío sería `None`, nunca 0.

## Las trampas

1. **La primera hoja `Grafico` es un pivote truncado solo de Novillos** (60 semanas hasta
   2014-11-15) con una fila `Total general`. El lector exige la hoja `DCP3 BDD` por nombre exacto y
   rechaza si no está, en vez de caer en la primera hoja.
2. **Las columnas derivadas no coinciden con la fecha.** Hay 52.167 celdas con fórmula (987 en
   `Fin`, 12.790 en cada una de `Semana`/`Año`/`Trimestre`/`Mes`, etc.) y el resto escrito a mano.
   Contra `Fin`: 6.767 filas no coinciden con el año-semana ISO, 169 tienen otro `Año`, 2.180 otro
   `Trimestre` o `Mes`, y dos fechas traen dos números de semana distintos (`2025-02-22`: 7 y 8;
   `2026-09-12`: 35 y 36). `Ini` está mal en 687 filas y una dice `|`. Solo se usa `Fin`, que da
   689 sábados consecutivos sin huecos.
3. **`Dressing` no es el porcentaje de dressing**, es la brecha `rendimiento_4ta /
   rendimiento_3ra − 1`, negativa (primera fila: -0,09788866; TOTAL de Vacas al 2026-12-05:
   -0,07738549). Los rendimientos en 3ra y 4ta son las fracciones (0,52–0,62). En 26.133 filas las
   tres columnas están redondeadas a 3 decimales, así que la identidad solo vale dentro del
   redondeo; en los totales con más decimales cierra a 1e-12. Además, 18 filas de Novillos al
   2026-03-28 repiten la brecha -0,0771426264 y otras 47 filas difieren más de 0,002 de la
   identidad: no se corrige ni se exige la identidad.
4. **`TOTAL` (1.374 filas) y `Total` (4 filas: semanas que terminan el 2026-10-31 y el 2026-11-07,
   en las dos categorías) conviven.** Filtrar por `== "TOTAL"` pierde las dos semanas más nuevas;
   el lector normaliza sin distinguir mayúsculas.
5. **Diez claves `(semana, categoria, establecimiento)` se repiten.** Dos son pares idénticos exactos
   (Vacas `FRIGORIFICO CUAREIM LTDA.` al 2014-12-27 y Vacas `TOTAL` al 2024-05-18) y se descartan
   contando (`duplicadas` = 2); las otras ocho (semanas de 2014-03-22 a 2014-06-28, con la primera
   fila de la semana siguiente intercalada antes del bloque) tienen valores distintos y se devuelven
   las dos (`repetidas` = 8). Ejemplo medido al 2014-03-22 Novillos Las Piedras: 1.787 y 1.446
   cabezas; el TOTAL 21.345 y la suma de las 22 filas 21.273, mientras que quitando una cae a
   19.486, así que el total parece contar ambas. Al 2022-08-20 Vacas tiene 22 establecimientos y no
   tiene fila `TOTAL`: el lector no lo sintetiza y `resumen()["sin_total"]` lo lista.
6. **26 filas con rendimientos imposibles.** 23 establecimientos de Novillos al 2022-05-21 tienen
   en las tres columnas de rendimiento los mismos valores que los pesos (552, 333, 306…); los dos
   `TOTAL` al 2025-04-12 tienen los rendimientos ×100 (57,7516 y 53,4559; 53,5719 y 49,3853); el
   `TOTAL` de Novillos al 2020-08-08 tiene el `Dressing` con el signo cambiado (+0,0821338). Las
   tres columnas quedan **sin rango a propósito** y `resumen()` declara sus extremos (máximos 552,
   333 y 306).
7. **Licencia y términos.** INAC no declara una licencia abierta; sus condiciones de uso están en
   <https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac>.
   El lector es local, no publica una URL propia y el sello queda con `licencia=None`.

## Verificación

- 37 tests sin red y 1 `red` contra el archivo real.
- Fixture: `tests/fixtures/inac_dressing_semanal_recorte.xlsx` (25 KB), recorte fiel de las seis
  últimas semanas de `DCP3 BDD` (2026-10-31 a 2026-12-05, 237 filas), sin la hoja `Grafico`; los
  tests retocan el recorte para cada trampa.
- `PYTHONPATH=src python -m uydatos.verificar inac_dressing_semanal --salida v.json`: 32.024 filas,
  10 columnas, 3.449.100 bytes, sha256 `85ae5002…`.
- `ruff check` y `ruff format --check` sin observaciones; la suite sin red queda en 2.607 tests
  pasados y 87 deseleccionados (los `red`).
