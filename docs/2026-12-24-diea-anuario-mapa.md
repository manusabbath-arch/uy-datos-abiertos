# Anuario Estadístico Agropecuario 2026 (DIEA-MGAP): mapa y decisión sobre existencias

Medido el **2026-12-24** (hora de Montevideo). El Centro de Descargas del MGAP alcanza; `www.gub.uy` y
`catalogodatos.gub.uy` no responden desde el entorno (timeout de 20 s). El listado de SharePoint de
`https://descargas.mgap.gub.uy/DIEA/Anuarios/Anuario2026/` redirige con **302** a
`.../DIEA/Anuarios/Forms/AllItems.aspx?RootFolder=%2FDIEA%2FAnuarios%2FAnuario2026` y no expone los
nombres en el HTML visible: los deja en el JavaScript `WPQ1ListData` y pagina de a 30 elementos.

## Cómo está armado el Anuario 2026

La carpeta raíz `Anuario2026/` contiene la carpeta `Descargas/` y `ANUARIO2026.pdf` (115.148.507 bytes,
`Last-Modified` 16/10/2026). Los cuadros están en `Descargas/`, por capítulo:

| Carpeta | Capítulo | Contenido medido |
|---|---|---|
| `CAPI/` | 1. Información macroeconómica | `126_001` a `126_003` (los tres con el mismo contenido de «Principales indicadores Macroeconómicos del Año 2025», distinto sha256), `126_004` (Cuadro 4, endeudamiento del sector agropecuario) y `126_005` (Cuadro 5, endeudamiento de las principales industrias vinculadas), más gráficos y separadores. 18 archivos en el listado. |
| `CAPII/` | 2. Producción | 207 rutas únicas en 8 páginas del listado. Grupos: `226_1` regiones agropecuarias; `226_2` ganadería (22 cuadros: declaraciones juradas, existencias, faena, producción de carne y lana, equinos); `226_3` lechería; `226_4` campo natural; `226_5` carne suina; `226_6` cultivos (colza, etc.); `226_7` arroz; `226_8` fruticultura; `226_9` papa; `226_10` forestal; `226_11` semillas; `226_12` pesca. |
| `CAPIII/` | 3. Precios | `326-1_*` precios de productos, insumos y servicios por año; `326_2_*` mercado de tierras (operaciones, superficie, precios y compraventas por departamento). El listado muestra 30 archivos en la primera página y hay más. |
| `CAPIV/` | 4. Comercio exterior | `426_1_*` exportaciones e importaciones por producto (muestreados: Cuadro 7 semen y embriones, Cuadro 15 lácteos, Cuadro 19 agrícolas). El listado muestra 30 archivos en la primera página y hay más. |
| `ANEXO/` | Anexo | `cuadro1` a `cuadro8` sobre trabajo y ocupación en el sector agropecuario (puestos de trabajo, edad, sexo, categoría de ocupación, nivel educativo, tamaño de empresa y no registro). |

Los patrones de nombre no son los de 2023: en 2026 los cuadros cuelgan de `Descargas/CAPII/` (con
`Descargas` y `CAPII` en mayúsculas), no de `CapII/`, y los archivos se llaman `226_2_010.xlsx`, no
`223_2_003.xlsx`.

## El cuadro elegido

**Título exacto (A3):** `Cuadro 10. Existencias de vacunos y ovinos por año agrícola (1) según departamento, en miles de cabezas .`
(el espacio antes del punto final está en la planilla).

- **URL:** <https://descargas.mgap.gub.uy/DIEA/Anuarios/Anuario2026/Descargas/CAPII/226_2_010.xlsx>
- **Hoja:** `226_2_010` (única)
- **Bytes:** 22.650
- **sha256:** `1e60c62c6e886df51237f88dc7e0ebd20fe1dc7431ea5cdb158a9fe349e9dda3`
- **Forma de la hoja:** 54 filas x 11 columnas (con datos en A:I; J y K vacías), 3 celdas combinadas
  (A1:E1, A3:E3, A4:C4), cabecera de años en la fila 5, título en la fila 3, fuente en A52 y nota en A53.
- **Datos:** 304 observaciones = 19 departamentos x 2 especies (vacunos, ovinos) x 8 años agrícolas
  (2018 a 2025), en **miles de cabezas**. La columna A trae el nombre del departamento sin cabecera
  propia. Hay filas vacías separadoras y dos filas de total (`TOTAL VACUNOS` en la 7, `TOTAL OVINOS` en la
  30).
- **Máximo y mínimo medidos:** 1.339,407 (Salto, ovinos, 2019) y 1,637 (Montevideo, vacunos, 2020);
  todos los valores son no negativos.

### Por qué este y no otro

El Anuario 2026 **no publica el cruce departamento x categoría**. El Cuadro 9 (`226_2_009.xlsx`, 21.573
bytes, sha256 `091cc058a35ab38f55c5cdedd9c702350fe565dd2349155c51e001c618aac4fb`) trae existencias por
categoría (toros, vacas de cría, novillos, etc.) pero solo a nivel nacional; el Cuadro 10 las trae por
departamento y especie. Se eligió el Cuadro 10 por conservar la dimensión departamento, que es utilizable
para consultas regionales, y porque su forma es estable y verificable. El Cuadro 9 queda como candidato
para un lector separado si hace falta la apertura por categoría.

## Trampas medidas

1. **Formato de impresión.** Título combinado arriba, cabecera en la fila 5 con la celda A vacía y
   columnas J–K vacías. Las columnas de años se localizan por el texto de sus celdas (2018 a 2025),
   no por posición; el título y la fuente se exigen por texto.
2. **Dos bloques con orden distinto.** Vacunos empieza por Tacuarembó (fila 9) y ovinos por Salto (fila
   32); el mismo departamento aparece dos veces. Sin seguir el estado del bloque se mezclan especies.
   El lector exige `TOTAL VACUNOS` y `TOTAL OVINOS`, y los 19 departamentos en cada bloque.
3. **Los totales de 2018 no cierran por 1.** Medido: vacunos 11.468 contra suma 11.467; ovinos 6.399
   contra 6.398. De 2019 en adelante cierran (diferencia < 1e-6). El lector valida con tolerancia de 1
   unidad y descarta las filas de total para no duplicar al sumar.
4. **Año agrícola al 30 de junio.** La nota `(1) Al 30 de junio de cada año.` define el corte; sin ella
   el año sería ambiguo. El lector exige la nota y la fuente `MGAP-DIEA ... Declaración Jurada de DICOSE`.
5. **Unidad y ruido numérico.** Son miles de cabezas y los valores son flotantes de Excel
   (`11582.195999999996`); no se redondean ni se multiplican por mil.
6. **Comodines de impresión.** En este cuadro no hay celdas vacías (0 de 304); si aparecen «…», «-» o
   «s/d», el lector las devuelve como `None` (nunca cero).
7. **Licencia.** La ficha de la publicación del MGAP (14/10/2026,
   `https://www.gub.uy/ministerio-ganaderia-agricultura-pesca/comunicacion/publicaciones/anuario-estadistico-agropecuario-2026`)
   no declara licencia, y el XLSX tampoco trae términos. En `docs/licencias.json` queda
   `licencia: null` y `licencia_url: null`; no se le atribuye la `odc-uy` de los datasets del catálogo.

## Decisión: **GO**

El Cuadro 10 tiene forma estable, cabecera identificable por texto, 304 filas verificables y un total
publicado que sirve de control salvo la diferencia de redondeo de 2018. Se implementó el lector estricto
`uydatos.diea_anuario_existencias` (fixture real de 22.650 bytes, tests sin red y un test `red` con el
ancla de 304 filas / 22.650 bytes / sha256 `1e60c62c…`).
