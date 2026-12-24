# Rechazos y límites: los casos del corpus de fallos

<!-- Generado por scripts/generar_docs.py; no editar a mano. -->

Cada caso es un defecto de datos que **no da error** y produce una respuesta creíble pero falsa: el lector promete un contrato, el caso lo rompe y un test sin red lo reproduce. La fuente es [`fallos.json`](fallos.json); qué es el corpus, cómo crece y qué no prueba está en [`2026-12-09-corpus-de-fallos.md`](2026-12-09-corpus-de-fallos.md).

Corpus versión 1 · fecha de la medición: 2026-12-09.

## Las categorías

| Categoría | Qué agarra |
|---|---|
| `respuesta_de_error_que_parece_ausencia` | La fuente contesta con un error, un texto de error o un cuerpo vacío, y el archivo se puede leer como si simplemente no hubiera dato. |
| `unidad_invertida` | El valor y su unidad vienen en la columna del otro; leerlo tal cual da un precio o una magnitud creíble pero falsa. |
| `unidad_mezclada` | La misma columna mezcla unidades (caja con unidad, m³ con toneladas) y agregar sin separarlas compara cosas distintas. |
| `dato_no_finito` | Un valor es `nan` o `inf`: se puede parsear como número, pero no se puede restar ni comparar como número. |
| `archivo_truncado` | El archivo llega cortado y se puede parsear igual: queda publicado como completo. |
| `clave_duplicada` | La clave que identifica una fila se repite, así que no se puede decir cuál de las dos cambió. |
| `semantica_incompatible` | El archivo mezcla registros de otra clase (llamados, anulaciones, altas) que se parecen a los datos pero no son el dato. |
| `separacion_decimal` | El separador decimal cambia por fila o por localidad; un lector con un solo separador pierde lecturas sin dar error. |
| `codificacion` | La codificación no es la esperada y el texto se ve casi bien: cambia el nombre de una columna o de un valor sin fallar. |
| `orden_de_columnas` | Son las mismas columnas en otro orden; el lector compara por posición y el mismo dato en otra columna es otro dato. |

## Los casos

| Caso | Lector | Categoría |
|---|---|---|
| [`ancap-unidad-invertida`](#ancap-unidad-invertida) | `uydatos.ancap` | `unidad_invertida` |
| [`bcu-respuesta-mala`](#bcu-respuesta-mala) | `uydatos.bcu` | `respuesta_de_error_que_parece_ausencia` |
| [`compras-llamados-y-anulaciones`](#compras-llamados-y-anulaciones) | `uydatos.compras` | `semantica_incompatible` |
| [`compras-unidad-mezclada`](#compras-unidad-mezclada) | `uydatos.compras` | `unidad_mezclada` |
| [`inumet-fila-de-error`](#inumet-fila-de-error) | `uydatos.inumet` | `respuesta_de_error_que_parece_ausencia` |
| [`mides-codificacion`](#mides-codificacion) | `uydatos.mides` | `codificacion` |
| [`ose-separador-decimal`](#ose-separador-decimal) | `uydatos.ose` | `separacion_decimal` |
| [`red-cuerpo-corto`](#red-cuerpo-corto) | `uydatos.red` | `archivo_truncado` |
| [`revisiones-clave-repetida`](#revisiones-clave-repetida) | `uydatos.revisiones` | `clave_duplicada` |
| [`revisiones-nan`](#revisiones-nan) | `uydatos.revisiones` | `dato_no_finito` |
| [`revisiones-orden-columnas`](#revisiones-orden-columnas) | `uydatos.revisiones` | `orden_de_columnas` |

## `ancap-unidad-invertida`

- **Categoría:** `unidad_invertida` — El valor y su unidad vienen en la columna del otro; leerlo tal cual da un precio o una magnitud creíble pero falsa.
- **Lector:** `uydatos.ancap` · fuente: ANCAP
- **Origen:** medido el 2026-10-04; declarado en la tabla de trampas del README
- **Entrada:** CSV de precios con `Valor` en la columna `Unidad` y `$/lt` en la columna `Valor`
- **Contrato:** Si `Valor` trae un número donde va la unidad, el archivo está invertido y no se lee.
- **Esperado:** `AncapInvalido` con el motivo «invirtió las columnas»: un 58,68 en pesos por litro se leería como 58,68 litros.
- **Cómo se reproduce:** `pytest -q tests/test_trampas.py -k "ancap and Valor"`
- **Test:** `tests/test_trampas.py::test_la_trampa_declarada`
- **No cubre:** Cubre la inversión completa; no cubre un archivo donde sólo algunas filas estén invertidas.

## `bcu-respuesta-mala`

- **Categoría:** `respuesta_de_error_que_parece_ausencia` — La fuente contesta con un error, un texto de error o un cuerpo vacío, y el archivo se puede leer como si simplemente no hubiera dato.
- **Lector:** `uydatos.bcu` · fuente: BCU (web service SOAP)
- **Origen:** medido el 2026-10-09; CHANGELOG 0.1.0 y la tabla de trampas del README
- **Entrada:** XML de respuesta con `status=2` y `codigo=1`, sin una sola cotización
- **Contrato:** El BCU devuelve `200` con un estado de error en el cuerpo: eso no es un mes sin cotización.
- **Esperado:** `BcuInvalido` con el motivo «respuesta mala» al leer el XML como serie del dólar.
- **Cómo se reproduce:** `pytest -q tests/test_trampas.py -k "bcu and respuesta"`
- **Test:** `tests/test_trampas.py::test_la_trampa_declarada`
- **No cubre:** Cubre el error declarado en `respuestastatus`; no cubre una respuesta con `status=1` y cotizaciones parciales.

## `compras-llamados-y-anulaciones`

- **Categoría:** `semantica_incompatible` — El archivo mezcla registros de otra clase (llamados, anulaciones, altas) que se parecen a los datos pero no son el dato.
- **Lector:** `uydatos.compras` · fuente: ARCE (OCDS)
- **Origen:** medido sobre 2024 y 2025; CHANGELOG 0.7.0
- **Entrada:** ZIP con un award activo, un llamado y una anulación; el armado del ZIP agrega además un llamado en `l-03-2025.json`, así que el archivo trae cuatro registros
- **Contrato:** Un llamado trae montos estimados y una anulación no apunta a una adjudicación publicada: ninguno de los dos es gasto.
- **Esperado:** `leer_adjudicaciones` devuelve 1 registro: sólo el award activo.
- **Cómo se reproduce:** `pytest -q tests/test_compras.py::TestQueEsUnaCompra::test_llamados_y_anulaciones_no_son_compras`
- **Test:** `tests/test_compras.py::TestQueEsUnaCompra::test_llamados_y_anulaciones_no_son_compras`
- **No cubre:** No cubre las adjudicaciones en estado `cancelled` o `unsuccessful`: eso está en el test de al lado y en `resumen()`.

## `compras-unidad-mezclada`

- **Categoría:** `unidad_mezclada` — La misma columna mezcla unidades (caja con unidad, m³ con toneladas) y agregar sin separarlas compara cosas distintas.
- **Lector:** `uydatos.compras` · fuente: ARCE (OCDS)
- **Origen:** medido el 2026-11-28 sobre 2025; CHANGELOG 0.21.0
- **Entrada:** Cinco precios del mismo catálogo: tres por UNIDAD en UYU, uno por CAJA en UYU y uno por UNIDAD en USD
- **Contrato:** `precios_de_referencia()` agrupa por catálogo, unidad y moneda, y nunca compara una caja con una unidad.
- **Esperado:** Exactamente tres grupos: UNIDAD/UYU con n=3 (mínimo 1,0, mediana 1,2, máximo 1,4, dos organismos), CAJA/UYU con n=1 y UNIDAD/USD con n=1.
- **Cómo se reproduce:** `pytest -q tests/test_compras.py::TestPreciosDeReferencia::test_agrupa_por_catalogo_unidad_y_moneda_sin_mezclar`
- **Test:** `tests/test_compras.py::TestPreciosDeReferencia::test_agrupa_por_catalogo_unidad_y_moneda_sin_mezclar`
- **No cubre:** No normaliza unidades entre sí (una caja de 100 unidades sigue siendo otra unidad); no corrige el nombre del catálogo.

## `inumet-fila-de-error`

- **Categoría:** `respuesta_de_error_que_parece_ausencia` — La fuente contesta con un error, un texto de error o un cuerpo vacío, y el archivo se puede leer como si simplemente no hubiera dato.
- **Lector:** `uydatos.inumet` · fuente: INUMET
- **Origen:** medido el 2026-10-09 en los dos archivos completos; CHANGELOG 0.3.0
- **Entrada:** CSV con la fila `; please try again later.;` antes de una observación válida
- **Contrato:** Una fila sin fecha —y la que trae el texto de un error del servidor en `estacion_id`— no es una observación: se saltea y se cuenta.
- **Esperado:** `filas_sin_dato(ruta) == 1` y `leer_archivo(ruta, ('temp_aire',))` devuelve una sola fila, `('Salto G3', 20.0)`, sin levantar.
- **Cómo se reproduce:** `pytest -q tests/test_trampas.py -k "inumet and servidor"`
- **Test:** `tests/test_trampas.py::test_la_trampa_declarada`
- **No cubre:** No mide cuántas filas se pierden en los archivos reales ni si ese conteo llega al sello de procedencia.

## `mides-codificacion`

- **Categoría:** `codificacion` — La codificación no es la esperada y el texto se ve casi bien: cambia el nombre de una columna o de un valor sin fallar.
- **Lector:** `uydatos.mides` · fuente: MIDES (1.869 indicadores)
- **Origen:** medido el 2026-10-09; CHANGELOG 0.3.0 y docs/2026-10-09-mides-medicion.md
- **Entrada:** Un CSV de indicador guardado en UTF-8, cuando la familia se publica en cp1252
- **Contrato:** La codificación no se adivina: el encabezado tiene que cerrar en `año, valor` o el archivo se rechaza.
- **Esperado:** `MidesInvalido` con el motivo «termina en»; leerlo como cp1252 renombraría `año` a `aÃ±o` sin dar error.
- **Cómo se reproduce:** `pytest -q tests/test_mides.py::TestLeerArchivo::test_un_archivo_en_utf8_lo_detecta_el_encabezado`
- **Test:** `tests/test_mides.py::TestLeerArchivo::test_un_archivo_en_utf8_lo_detecta_el_encabezado`
- **No cubre:** Detecta la codificación por el encabezado, no por el cuerpo: un archivo con encabezado válido y cuerpo en otra codificación no está cubierto.

## `ose-separador-decimal`

- **Categoría:** `separacion_decimal` — El separador decimal cambia por fila o por localidad; un lector con un solo separador pierde lecturas sin dar error.
- **Lector:** `uydatos.ose` · fuente: OSE (CKAN propio)
- **Origen:** medido el 2026-10-25; CHANGELOG 0.16.0 y docs/2026-10-25-ose-medicion.md
- **Entrada:** CSV de calidad del agua con pH con coma en Salto y con punto en Montevideo
- **Contrato:** El separador decimal se decide por fila y se informa: el valor va separado del formato en que vino.
- **Esperado:** Salto 6,8 con `punto_decimal: false` y Montevideo 6,9 con `punto_decimal: true`.
- **Cómo se reproduce:** `pytest -q tests/test_ose.py::test_lee_las_dos_formas_de_separador_decimal`
- **Test:** `tests/test_ose.py::test_lee_las_dos_formas_de_separador_decimal`
  - también: `tests/test_ose.py::test_un_tercer_formato_de_numero_se_rechaza`
- **No cubre:** El flag `punto_decimal` permite detectar la mezcla, pero el lector no corrige un punto usado como separador de miles: ese formato se rechaza.

## `red-cuerpo-corto`

- **Categoría:** `archivo_truncado` — El archivo llega cortado y se puede parsear igual: queda publicado como completo.
- **Lector:** `uydatos.red` · fuente: cualquier descarga con `Content-Length`
- **Origen:** medido el 2026-11-16 con el ZIP de compras de 27 MB; corregido en 0.21.3
- **Entrada:** Respuesta que declara `Content-Length: 100` y entrega 6 bytes (`a;b\n1;`)
- **Contrato:** Una bajada más corta que su `Content-Length` no se publica como completa: se reintenta.
- **Esperado:** El segundo intento entrega el cuerpo entero, `intentos == 2` y `bajar()` devuelve el archivo completo.
- **Cómo se reproduce:** `pytest -q tests/test_red.py::TestBajar::test_una_respuesta_mas_corta_que_su_content_length_se_rebaja`
- **Test:** `tests/test_red.py::TestBajar::test_una_respuesta_mas_corta_que_su_content_length_se_rebaja`
  - también: `tests/test_red.py::TestBajar::test_si_siempre_llega_cortada_no_se_publica_y_el_error_da_las_cifras`
- **No cubre:** Sin `Content-Length` no hay promesa contra la que medir y lo que llegó se publica tal cual; ese camino tiene su test propio.

## `revisiones-clave-repetida`

- **Categoría:** `clave_duplicada` — La clave que identifica una fila se repite, así que no se puede decir cuál de las dos cambió.
- **Lector:** `uydatos.revisiones` · fuente: cualquier CSV comparado con `comparar()`
- **Origen:** CHANGELOG 0.13.0; medido sobre catálogos con filas repetidas
- **Entrada:** CSV con dos filas para `('gasoil', '2026', '8')` y precios distintos
- **Contrato:** Con la clave repetida no se puede decir cuál de las dos filas cambió: se rechaza con el motivo.
- **Esperado:** `RevisionInvalida` que nombra el archivo, el número de fila y la clave repetida.
- **Cómo se reproduce:** `pytest -q tests/test_revisiones.py::test_una_clave_repetida_se_rechaza_con_el_motivo`
- **Test:** `tests/test_revisiones.py::test_una_clave_repetida_se_rechaza_con_el_motivo`
- **No cubre:** No decide cuál de las dos filas vale; el llamador tiene que elegir una clave que no se repita.

## `revisiones-nan`

- **Categoría:** `dato_no_finito` — Un valor es `nan` o `inf`: se puede parsear como número, pero no se puede restar ni comparar como número.
- **Lector:** `uydatos.revisiones` · fuente: cualquier CSV comparado con `revisadas()`
- **Origen:** encontrado el 2026-12-09 leyendo `_numero()`; corregido en 0.21.5
- **Entrada:** Dos copias de la misma tabla donde `2026-01` pasa de `nan` a `5`
- **Contrato:** Un valor que no es un número finito no se resta: la fila se cuenta en `no_numericas`, no se saltea en silencio.
- **Esperado:** `revisadas == 0` y `no_numericas == 1`; antes del arreglo, `abs(nan) > tolerancia` daba falso y la revisión desaparecía de los dos conteos.
- **Cómo se reproduce:** `pytest -q tests/test_revisiones.py::test_revisadas_no_pierde_el_cambio_de_nan_a_un_numero`
- **Test:** `tests/test_revisiones.py::test_revisadas_no_pierde_el_cambio_de_nan_a_un_numero`
- **No cubre:** Cuenta la fila como no numérica; no reconstruye el valor que la fuente quiso publicar.

## `revisiones-orden-columnas`

- **Categoría:** `orden_de_columnas` — Son las mismas columnas en otro orden; el lector compara por posición y el mismo dato en otra columna es otro dato.
- **Lector:** `uydatos.revisiones` · fuente: informes de `uydatos.verificar`
- **Origen:** encontrado el 2026-12-09; corregido en 0.21.5
- **Entrada:** Dos informes de verificar de la misma fuente con columnas `['a','b']` y `['b','a']`
- **Contrato:** El mismo juego de columnas en otro orden es un cambio de forma: el informe semanal lo informa y `comparar()` lo rechaza.
- **Esperado:** Va en `columnas` con `{'nuevas': [], 'idas': [], 'orden': true}`, la fuente no cuenta como sana y `markdown()` dice «mismo juego en otro orden».
- **Cómo se reproduce:** `pytest -q tests/test_revisiones.py::test_desde_json_avisa_si_las_columnas_cambian_de_orden`
- **Test:** `tests/test_revisiones.py::test_desde_json_avisa_si_las_columnas_cambian_de_orden`
  - también: `tests/test_revisiones.py::test_un_encabezado_distinto_se_rechaza`
  - también: `tests/test_verificar.py::test_el_cambio_de_orden_de_columnas_llega_al_codigo_de_salida`
- **No cubre:** Informa el cambio; no dice qué columnas se movieron ni desde qué versión del lector.
