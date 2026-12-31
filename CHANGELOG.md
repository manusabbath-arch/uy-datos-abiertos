# Cambios

## Sin publicar

## 0.22.24 — 2026-12-31

Dos lectores nuevos (`ute` y `comap`) y una forma de leer planillas de a una fila, sin cargarlas enteras.

**Al actualizar:** no se quitó ninguna función pública ni cambió ningún campo existente.

- **Lector nuevo `ute`:** bandas horarias (punta, llano, valle) y costo de energía de un CSV horario del portal de
  UTE, para TRS, TRD y TRT. Usa el pliego vigente desde el 2026-01-01 (sin IVA) y los 15 feriados 2026 que publica
  UTE —no los 5 pagos—; rechaza horas fuera de 2026, repetidas y meses incompletos de TRS.
- **Lector nuevo `comap`:** los proyectos de inversión que la COMAP recomendó aprobar en 2025 y en el primer semestre de
  2026, con el RUT de la empresa. Rechaza la planilla si un mes no cierra con su hoja `Resumen`.
- `hojas.iterar` lee una hoja de a una fila. La de la COMAP de 2025 declara 1.048.576 filas: con `leer` tarda 58 segundos y
  usa 4,8 GB; con `iterar`, menos de uno. `hojas.nombres` ya no carga el libro entero.

## 0.22.23 — 2026-12-30

Arregla un error de la 0.22.22 al buscar precios de referencia en `compras`, y catorce lectores dicen hasta qué período llega
la copia.

**Al actualizar:** no se quitó ninguna función pública ni cambió ningún campo. El JSON de `bcu serie` y de `ine_ipc ver` suma
una clave, `cobertura`.

- **`compras.precios_de_referencia` ya no se corta con un precio ínfimo.** La proporción con la mediana se redondeaba a 0 y
  al ordenar los atípicos dividía por cero. En el archivo de 2025 pasaba al buscar «limpieza» o «vigilancia». El precio
  se señala como los demás, con `veces_la_mediana` en cifras significativas.
- **Hasta qué período llega cada copia.** El módulo nuevo `cobertura` y una función `cobertura_temporal()` en catorce lectores
  dan `desde`, `hasta`, si es un dato o un vencimiento, y el motivo cuando no se sabe. `bcu serie` e `ine_ipc ver` lo agregan
  al JSON. Los que faltan están listados en `docs/cobertura.md`.
- `catalogo.origen(..., con_evidencia=True)` agrega la URL y la fecha en que se consultó la licencia. Las fichas de OSE, INIA e
  INAC la documentan.

## 0.22.22 — 2026-12-29

Seis lectores nuevos (`ancap_gas`, `anep_egresos`, `ciclovia`, `mef_deuda`, `ose_metropolitano` y `ursea_sanciones`), las
Elecciones BPS 2026 en `elecciones`, y salida en CSV y JSON desde la línea de comandos.

**Al actualizar:** no se quitó ninguna función pública ni cambió su firma, pero hay archivos que antes se leían mal y ahora se
rechazan: un número con punto decimal en `ancap`, `ancap_ventas` y `ursea.leer_ex_planta`, y `NaN` o infinito en
`bps_observatorio` y `compras`. `inale_precio_industria` no funciona en la 0.22.21.

- README y sitio: **«No es oficial»**, y qué hacer si una cifra no coincide con la del organismo. `CONTRIBUTING.md`: la regla
  para quien usa asistentes de IA. La plantilla de bug pide, opcional, la fecha y el sha256 del archivo.
- `docs/2026-11-04-mcp-francia.md`: el MCP de data.gouv.fr leído en su código, con lo que se tomó y lo que se rechazó.
- **`inale_precio_industria` vuelve a bajar el archivo.** Lo buscaba en la página del precio en tambo, que lo enlazaba por
  error y el 29/12/2026 dejó de hacerlo. Ahora usa la página de la industria, que publica hasta 2026-09: un mes menos
  que la copia anterior, con los demás idénticos.
- `inac_faena_semanal`: documentado que INAC corrige semanas ya publicadas. El test contra la fuente real fija una semana
  de 2025 en vez de la última.
- **`verificar`: el informe semanal separa «rompió» de «no contestó» y «no se verifica».** El 28/12/2026 dijo «rompió» en
  seis fuentes y cinco no estaban rotas. Un 404 o un 410 sigue siendo «rompió», y una fuente que no contesta sigue
  dando código 1. La regla es `red.no_contesto()`, la misma de los tests contra las fuentes reales.
- **`verificar`: el sello de `limites` y `capas` ya no cambia con la hora del servidor.** El WFS la escribe en `timeStamp`,
  y el mismo dato daba un sha256 distinto en cada bajada. Un adaptador declara esos campos en `ignorar`.
- Línea de base de `inale_leche`, `ine_ech`, `dinagua`, `parlamento`, `limites` y `capas`, al día con lo medido en diciembre
  de 2026.
- **`ancap_gas`: ventas mensuales de gas natural por zona geográfica.** Dataset
  `ancap-ventas-gas-natural-por-zona` del catálogo nacional, resuelto por `package_show` con la URL
  conocida como respaldo. Medido el 2026-12-28: 8.745 bytes, 186 filas (93 meses × 2 zonas, de
  2019-01 a 2026-09), 2 filas con 5 campos (2023-02 y 2023-03, LITORAL) donde falta
  `TransporteInterrumpible` y el 5.º es `GasConsumido`, y 78 ceros reales en interrumpible. Otra fila de
  5 campos se rechaza.
  [Medición](docs/2026-12-28-ancap-gas.md)
- **`salida`: una tabla con columnas declaradas, en CSV (RFC 4180) y JSON.** Una fila que no cumple se rechaza. Las
  series salen siempre como `fecha`, `serie`, `valor`; un `None` es vacío o `null`, nunca cero.
- **`bcu serie --formato csv|json`.** El promedio mensual y los días que lo forman, como dos series. `--sello ARCHIVO`
  escribe la procedencia aparte; `bcu` todavía no tiene sello y sale `null`. Sin `--formato`, el texto de siempre.
- **`--formato` y `--sello` también en `ine_ipc ver`, `compras resumen`, `inumet diaria` e `inumet resumen`.** El sello
  de una cifra calculada dice qué se hizo con la copia.
- **`feriados anio AAAA`:** los feriados de un año desde la línea de comandos, que antes no tenía.
- **`elecciones` lee las Elecciones BPS del 22/11/2026.** `leer_mesas_bps()`, `leer_orden_bps()` y `resumen_bps()`, y la
  orden `bps`, con `--formato`. Medido el 28/12/2026: 6.362 mesas en tres órdenes; en todas, anulados + en blanco +
  hojas = no observados, y la que no cierre se rechaza. Los habilitados no se suman entre órdenes. El plan circuital
  de esa elección trae `orden`. No se lee la nómina de candidatos, que trae la credencial cívica.
- **`ose_metropolitano`: conductividad medida, y cloruros y sodio estimados, del Sistema Metropolitano de OSE.** Diario
  desde 2023. Medido el 28/12/2026: 1.437 días. Los 9 sodios negativos publicados salen como `None`, y las 379
  estimaciones de enero a abril de 2026 que no salen de la fórmula de la ficha se listan sin corregirlas.
- **`ciclovia`: bicicletas por hora y por sentido en una ciclovía de Montevideo, desde agosto de 2024.** Es un solo punto.
  Medido el 28/12/2026: en 2025 faltan 51 días enteros, que salen como `None` y no como cero; un día incompleto no tiene
  total. Las 217 horas de día en cero en los dos sentidos se listan en `horas_dudosas`.
- `docs/cli.md` explica `--formato` y `--sello`, y la plantilla de lector los pide para uno nuevo.
- Documentación: `llms.txt` y `docs/fallos.md` generados con `scripts/generar_docs.py`, `CITATION.cff`,
  `docs/principios.md`, plantillas de issue y PR, y el índice de `docs/` completo, con un test que falla si falta
  un documento.
- `AGENTS.md`: punto de entrada para agentes, con enlaces a las reglas y qué hacer al trabajar en bucle.
- **`camara_granos` distingue el cortafuegos del sitio de un cambio de la fuente.** Si llega la página «One moment,
  please…» con HTTP 200, levanta `red.ErrorDeRed`. Si la página no trae enlaces fechados, el error dice qué título y
  cuántos bytes llegaron.
- **`opp_fdi` dice cuándo el tablero rechaza el pedido** (401, 403 o 451) con `FdiSinAcceso`, que hereda de
  `red.ErrorDeRed` y trae el código en `codigo`, en vez de un error de red genérico. Medido el 15/12/2026: la
  consulta y la raíz `/dashboard_fdi/` respondieron 403 desde servidores fuera de Uruguay, cuando el 14/12
  respondían 200; puede ser un bloqueo a pedidos del exterior, sin confirmar.
- **Redirigir la salida en Windows ya no corta un comando.** cp1252 no tiene el `→` que imprimen `revisiones`,
  `fuentes` y `observatorio`: el carácter se escribe escapado (`\u2192`).
- **`ancap serie` con un producto que no está en el archivo sale con código 1 y el motivo.** Antes imprimía solo el
  encabezado y salía con 0.
- `mef_deuda`: deuda bruta, activos financieros (liquidez de tesorería y otros activos) y deuda neta del
  Gobierno Central (MEF, Unidad de Gestión de Deuda), 13 períodos de 2016 a `2026 Trim. 3` en millones de
  USD, miles de millones de UYU y % del PIB. Medido el 23/12/2026: el XLSX de 24.005 bytes tiene la hoja
  `CG Debt Stock esp`, 195 filas largas (3 unidades × 5 indicadores × 13 períodos), etiquetas en la columna
  B con espacios iniciales, 207 columnas vacías al final y `2026 Trim. 3 (*)` preliminar en el bloque
  `% de PIB`; el nombre del archivo cambia cada trimestre y se resuelve desde la página de la UGD.
  Si la deuda neta no es la bruta menos los activos, o los activos no son la suma de sus dos partes, se rechaza.
  `python -m uydatos.mef_deuda`. Cierra #156.

- **`ancap`, `ancap_ventas` y `ursea.leer_ex_planta`: un número con punto decimal se rechaza en vez de leerse sin el
  punto.** `50.5` daba 505. El punto vale solo como separador de miles. `ancap` rechaza además un precio negativo y un
  mes fuera de 1 a 12. Medido el 26/12/2026: ninguna fila publicada de los tres archivos trae un punto decimal, y lo
  leído no cambia.

- `anep_egresos`: egresados de educación pública por departamento y año del Observatorio de la Educación de la
  ANEP, en tres XLSX de descarga directa: 6.° de Primaria (2015–2025), Ciclo Básico (2017–2025) y Bachillerato
  (2018–2025). Medido el 24/12/2026: 588 filas largas (532 sin los agregados `Total` e `Interior`), 19
  departamentos por año y nivel; Primaria trae **89 decimales de Excel** que se redondean sólo si están a
  1e-6 de un entero y los años 2020 y 2021 de Ciclo Básico y Bachillerato vienen como «2020 (b)» y «2021 (b)»
  (el sufijo va a `nota_anio`). Cierra #163.

- **`bcu.descargar` no guarda una respuesta que `leer_crudo` rechazaría.** El archivo malo quedaba en el disco y, como
  no se pisa lo que existe, el mes no se volvía a pedir. Un rango al revés da `BcuInvalido`. Un archivo malo que ya
  estaba en el disco no se toca: hay que borrarlo.
- **Un XML que declara una codificación que no se puede leer se rechaza con el error del lector** en `bcu`,
  `salto_grande`, `arce_llamados` y `arce_adjudicaciones`; lo mismo un archivo guardado de `ina` que no es UTF-8.

- **`ursea_sanciones`: sanciones de URSEA a empresas reguladas.** Dataset
  `ursea-ursea_basesanciones2019` del catálogo nacional, resuelto por el único CSV del dataset (el
  recurso dice `marzo-2025` pero se actualiza en el lugar). Medido el 2026-12-25: 2.685 filas,
  285.680 bytes, 4 fechas ilegibles conservadas con su texto crudo, `Importe ` y `Moneda ` con
  espacio final, `Moneda` con `Unidades Idexadas` y `-`, `Sector` con `Electricidad` y `Combustiles
  líquidos` (typo), 9 duplicadas. [Medición](docs/2026-12-25-ursea-sanciones.md)

- **La prueba en vivo de `bps_observatorio` deja de correr los lunes.** BPS ya estaba fuera del control semanal, pero
  `pytest -m red` la incluía. Tiene marcador propio, `red_a_mano`, y se corre solo a mano. El menú del Observatorio
  pasó de 91 a 92 nodos (medido el 26/12/2026); la lectura no cambia.

- **`hojas`: un XLSX dañado se rechaza siempre con `HojasInvalido`.** Escapaban `zlib.error`, `ValueError`, `TypeError`
  y otros según dónde cayera el daño: 363 de 1.464 variantes, medido el 26/12/2026. El `.xls` ya se trataba así.

- **La suite rompe un archivo de cada lector y exige que se rechace o se lea sin inventar** (`tests/test_corrupcion.py`).
  Un lector nuevo entra solo si deja su recorte en `tests/fixtures/`. En la primera corrida, el 26/12/2026, encontró:
  - `NaN` e infinito leídos como dato en `bps_observatorio` y `compras`; y un número de miles de dígitos leído como
    infinito en `bps_valores`, `impo_valores` y `ose`. Ahora se rechazan.
  - Un campo de CSV enorme, o un entero de miles de dígitos, que fallaban con `csv.Error`, `ValueError` u
    `OverflowError` en vez del error del lector, en 35 lectores. Quien atrapa `DatosInvalidos` ahora los atrapa.
  - `inac_dressing_semanal`, `inac_hacienda_semanal` e `ine_ech` dejaban escapar el error de un XLSX dañado: 144 de 300
    variantes en el primero.
- **`errores.lectura` y `errores.json_finito`**, para que un lector nuevo cumpla lo anterior sin escribirlo de nuevo.

## 0.22.21 — 2026-12-26

- **`impo_normas` lee el Código General del Proceso.** IMPO deja un salto sin escapar dentro de una cadena y
  el parser estricto rechazaba los 553 artículos (`codigo-general-proceso/15982-1988`, medido el 26/12/2026). Se
  aceptan saltos y tabulaciones; cualquier otro carácter de control se rechaza.
- **`NaN` e infinito ya no pasan por dato.** `float()` los acepta, y entraban como cifra en `ancap`, `ancap_ventas`,
  `ursea`, `mides`, `ibge`, `indec` y `salto_grande`. En `ursea` además anulaban la guarda que compara el total en
  pesos con el total en dólares. Medido el 26/12/2026 con 24.339 variantes corruptas de los archivos de los tests.
- **Un archivo ilegible se rechaza siempre con el error del lector.** En 21 módulos escapaba `UnicodeDecodeError`, que
  no es `DatosInvalidos`; también `BadZipFile` en `compras` y los errores internos de xlrd con un `.xls` cortado.
- **`verificar`: un lector que se cae no corta el informe semanal.** Prometía no levantar nunca y solo atrapaba
  `DatosInvalidos` y `OSError`.
- **`revisiones.desde_json`: una fuente que se recupera figura en `volvieron`.** Antes se informaba como cambio de
  columnas y ponía en rojo `--falla-si-cambio`.
- **La línea de comandos muestra el motivo y sale con código 1, sin traceback**, tanto con `python -m uydatos <lector>`
  como con `python -m uydatos.<lector>`. Un error de programación se sigue mostrando entero.
- **`calidad.marcar`: volver de un valor fuera de rango ya no se marca como salto.** La referencia es la última lectura
  válida, como decía la documentación.
- **`rut`: un dígito que no es ASCII («²») da `no_numerico`** en vez de levantar `ValueError`. Lo mismo en los enteros
  de `arroyos_montevideo`, `parlamento`, `residuos_playas_im`, `ursea` e `impo_normas`.
- **`rut`: un RUT en texto con decimales (`"12345678919.0"`) da `no_entero`.** Es el `float` de una planilla pasado a
  texto; se leía como `123456789190`, con los dígitos corridos. En una cédula no cambia nada, porque es ambiguo.
- **`red.bajar`: una bajada lenta que llegó entera se publica.** Se descartaba, y el reintento terminaba en un 416.

## 0.22.20 — 2026-12-26

- **Sitio: calculadora de ajuste paramétrico.** `ajuste-parametrico/` calcula `P1 = P0 × Σ (peso × índice del
  ajuste / índice base)` con el IPC, el IMS general y el ICCV del INE, o con valores a mano, y arma la nota con
  fuentes y sha256. La cuenta usa fracciones exactas y rechaza pesos que no suman 100 %. Los índices se bajan al
  publicar el sitio (`scripts/generar_indices.py`, también los lunes) y no se versionan.
  [Exploración](docs/2026-12-25-micro-apps.md)
- **`hojas`: un XLSX con el ZIP sano y el XML mal formado, o sin hojas, se rechaza con `HojasInvalido`.** Antes
  escapaba el error de la biblioteca de XML, y una sola planilla dañada cortaba la publicación del sitio.
- **`parlamento.leer_leyes` ya no rechaza el archivo entero por una ley repetida con contenido distinto.** Medido el
  25/12/2026: el CSV traía la 20559 dos veces (fecha 10/12 y 16/12, asunto 168297 y 170180). Esa ley no entra en
  `leyes` y sus versiones se informan en la clave nueva `en_conflicto`; el resto se devuelve igual.

## 0.22.19 — 2026-12-25

- **`camara_raciones`: alimentos balanceados de la Cámara Mercantil de Productos del País.** Precio por kilo en US$
  de 20 raciones (aves, cerdos, terneros, lecheras, carneros, equinos), a retirar de planta. Medido el 24/12/2026:
  el GET del XLSX (`2026.12.18.xlsx`) devolvió WAF HTML (~12 KB, «One moment, please…»); el scraper sí leyó la hoja
  `ESPAÑOL`. Las celdas son texto `USD 0.492` (a veces coma decimal); `USD 0.000` es cero publicado; `2026-09-25`
  está duplicada y se queda la columna de la derecha; la hoja `ENGLISH` no se lee. La Cámara no declara licencia.
  El control semanal no la baja (`SIN_VERIFICAR`) hasta que un runner obtenga el ZIP real.
  `python -m uydatos.camara_raciones`. [Medición](docs/2026-12-24-camara-raciones.md)

## 0.22.18 — 2026-12-24

- **Spike CONEAT en `descargas.mgap.gub.uy`:** la carpeta `DGRN/Comunicaciones/CONEAT_17_8_2026` (302 a
  SharePoint, archivos por 119.700.884 bytes; `.shp` de 116.790.136 y `.dbf` de 2.248.714) trae 33.560
  polígonos y un DBF de 5 campos (`AREA`, `PERIMETER`, `SUE_UTM_AJ`, `SUE_UTM__1`, `SC`) con 188 códigos
  de **grupo de suelos** y ningún padrón, departamento ni índice CONEAT por padrón. Un lector de DBF
  puro es viable (~60–100 líneas), pero no responde el `coneat_padron` bloqueado; no-go para ese
  objetivo. [Medición](docs/2026-12-24-coneat-spike.md)
- **`inac_rhe`: la Relación Hacienda/Exportación semanal de INAC.** El RHE de novillo y vaca (promedio móvil de
  3 semanas de hacienda en 4ta balanza sobre el ingreso promedio de exportación, en USD/kg canal), 1.145 semanas
  seguidas de 2005-01-02 a 2026-12-12. Medido el 24/12/2026 sobre `serie-rhe-12-12-2026.xlsx` (119.449 bytes,
  sha256 `04a1debd…6702`, hoja `Serie RHE`): la URL fechada `DD-MM-AAAA` cambia cada semana y la fecha del nombre
  es el fin de semana (el archivo está en la página de precios, no en la de RHE bovinos, que solo tiene PowerBI
  y PDF); la cabecera ocupa dos filas con celdas combinadas; el RHE no es el ACG spot ni el `inac_hacienda`
  mensual. Los términos de INAC restringen distribución y publicación sin permiso escrito: el lector queda de
  uso local, fuera de la URL pública del MCP. `python -m uydatos.inac_rhe`.
  [Medición](docs/2026-12-24-inac-rhe.md)
- **Términos de INAC: prohibición de redistribución.** Leído el 24/12/2026 en la página de términos del
  portal de INAC: «Cualquier distribución, publicación o explotación comercial o promocional del sitio
  web de INAC, o de cualquiera de sus contenidos, códigos, datos o materiales, está estrictamente
  prohibida, a menos de que el Usuario haya recibido el previo permiso expreso por escrito…». Alcanza
  al sitio, sus contenidos, códigos, datos y materiales. Los lectores `inac_hacienda` e
  `inac_novillo_tipo` quedan en `docs/licencias.json` con `licencia: null` y la URL de los términos en
  `licencia_url`; se mantienen en `uydatos` para instalación local y verificación, pero no se
  redistribuyen desde la URL pública del MCP hasta tener permiso escrito, y `precio_hacienda` se retira
  de `AGUA_AGRO` en `mcp-uruguay`. [Medición](docs/2026-12-24-licencias-inac.md)
- `inac_faena_semanal`: la faena semanal de bovinos y ovinos de INAC en cabezas por semana, 1146 semanas de
  2005-01-08 a 2026-12-19. Medido el 24/12/2026: el XLSX de 300.663 bytes trae dos hojas (`Bovinos` y `Ovinos`,
  sin porcinos) y 26 columnas de las que solo 8 tienen datos; cinco filas tienen fechas incoherentes (una termina el
  02/01/2015), cuatro celdas traen media cabeza, hay 32 vacíos en Ovinos y cuatro totales de Bovinos que no suman sus
  categorías. `python -m uydatos.inac_faena_semanal`. [Medición](docs/2026-12-24-inac-faena-semanal.md)
- **`inac_imex_semanal`: la evolución semanal de las exportaciones del sector cárnico de INAC (IMEx), denominador
  del RHE.** Exportaciones de carne bovina, ovina y otros productos en millones de USD, miles de toneladas peso
  carcasa y USD/tonelada, con su media móvil de 30 días. Medido el 24/12/2026 sobre el XLSX de 281.329 bytes (sha256
  `5a546d65…`, hoja `INAC`, 1.330 filas x 23 columnas): 1.303 semanas, todos sábados corridos de 2002-01-05 a
  2026-12-19, con años de 53 semanas (2005, 2011, 2016 y 2022). Trampas que corta: dos filas de cabecera y tres
  columnas vacías bajo OTROS PRODUCTOS; «Ton PC» está en miles de toneladas (M USD × 1e6 / (Ton PC × 1000) da el
  USD/Ton PC en las 1.303 filas); la «Fecha de actualización» de la hoja (16/12) es anterior a la última semana
  (19/12); 3 filas traen la ovina vacía (`None`, no 0) y la media móvil de 30 días viene publicada desde la primera
  fila. Los términos de INAC prohíben publicar o distribuir los contenidos sin permiso: el lector es local, la
  licencia queda `null` y `licencia_url` apunta a los términos. `python -m uydatos.inac_imex_semanal`.
  [Medición](docs/2026-12-24-inac-imex-semanal.md)
- **`inac_hacienda_semanal`: los precios semanales de la hacienda de INAC.** Cinco hojas (novillo, vaca,
  vaquillona, cordero y oveja) con 5.788 filas semana a semana; medido el 24/12/2026 sobre el XLSX de 1.151.501
  bytes (sha256 `f355b2f1…`): tres layouts distintos y hojas que declaran hasta 16.384 columnas (se leen
  acotadas; 2,35 s), una fecha en texto `31/02/2021` en NOVILLO se saltea y se cuenta (`sin_fecha = 1`),
  `Sem_Fin` no siempre son seis días, `Año`/`Mes`/`Sem` están a medio llenar y «en pie» y «en 4ta balanza» no
  son comparables (el novillo en 4ta cuesta 1,77 a 1,95 veces el en pie). INAC no declara licencia abierta: queda
  en `null` con sus términos de uso. `python -m uydatos.inac_hacienda_semanal`.
  [Medición](docs/2026-12-24-inac-hacienda-semanal.md)
- **`diea_anuario_existencias`: existencias de vacunos y ovinos por departamento del Anuario Estadístico
  Agropecuario 2026 (DIEA-MGAP).** 304 observaciones (19 departamentos x 2 especies x 8 años agrícolas,
  2018–2025) en miles de cabezas, al 30 de junio. Medido el 24/12/2026 sobre el Cuadro 10
  (`https://descargas.mgap.gub.uy/DIEA/Anuarios/Anuario2026/Descargas/CAPII/226_2_010.xlsx`, 22.650 bytes,
  sha256 `1e60c62c…`, hoja `226_2_010`, 54 filas x 11 columnas): el XLSX está formateado para imprimir, con
  título combinado y cabecera de años en la fila 5; los bloques vacunos y ovinos traen los departamentos en
  orden distinto; los totales de 2018 no suman los departamentos por 1; la nota define el corte al 30 de
  junio y la ficha del MGAP no declara licencia (`null`). `python -m uydatos.diea_anuario_existencias`.
  [Medición](docs/2026-12-24-diea-anuario-mapa.md)
- **`camara_raciones`: alimentos balanceados de la Cámara Mercantil de Productos del País.** Precio por kilo en US$
  de 20 raciones (aves, cerdos, terneros, lecheras, carneros, equinos), a retirar de planta. Medido el 24/12/2026:
  el GET del XLSX (`2026.12.18.xlsx`) devolvió WAF HTML (~12 KB, «One moment, please…»); el scraper sí leyó la hoja
  `ESPAÑOL`. Las celdas son texto `USD 0.492` (a veces coma decimal); `USD 0.000` es cero publicado; `2026-09-25`
  está duplicada y se queda la columna de la derecha; la hoja `ENGLISH` no se lee. La Cámara no declara licencia.
  El control semanal no la baja (`SIN_VERIFICAR`) hasta que un runner obtenga el ZIP real.
  `python -m uydatos.camara_raciones`. [Medición](docs/2026-12-24-camara-raciones.md)
- **`camara_granos`: la pizarra de granos de la Cámara Mercantil de Productos del País.** Precio por tonelada en US$
  de 34 productos (trigo, maíz, sorgo, avena, cebada, girasol, soja, canola y derivados) en 95 fechas, dos veces por
  semana. Medido el 24/12/2026 sobre el XLSX del 23/12/2026 (49.254 bytes, sha256 `3c66c74f…`, hoja `ESPAÑOL`, 45
  filas x 96 columnas): 3.230 celdas de precio —587 números, 642 rangos `180/190`, 1.561 «Nominal» y 440 asteriscos
  de 5 y 6— con un **180190** en U6 (trigo exportación, 2026-03-18) que se informa tal cual; la URL fechada
  (`2026.12.23_MIERCOLES.xlsx`) se resuelve en la página eligiendo la fecha más reciente, y el día del nombre no es
  el de la semana (2026-02-17 es martes y dice Miércoles). La Cámara no declara licencia. `python -m
  uydatos.camara_granos`. [Medición](docs/2026-12-24-camara-granos.md)
- **`inac_dressing_semanal`: la serie semanal de pesos, rendimiento y dressing de la faena de INAC.** 32.024 filas
  únicas (32.026 publicadas), 689 semanas seguidas de 2013-09-28 a 2026-12-05, dos categorías (novillos y vacas) y
  31 establecimientos más `TOTAL`. Medido el 24/12/2026 sobre el XLSX de 3.449.100 bytes (sha256 `85ae5002…`, dos
  hojas: `Grafico` es un pivote truncado solo de Novillos y `DCP3 BDD` es la tabla, 32.033 x 15): `Dressing` es
  `rendimiento_4ta / rendimiento_3ra - 1` (brecha negativa, no el porcentaje), las columnas `Semana`, `Año`,
  `Trimestre` y `Mes` no coinciden con la fecha en miles de filas, conviven `TOTAL` y `Total`, hay dos pares de
  filas idénticas y ocho claves repetidas con valores distintos; los rendimientos tienen 26 filas imposibles y
  quedan sin rango. INAC no declara licencia abierta. `python -m uydatos.inac_dressing_semanal`.
  [Medición](docs/2026-12-24-inac-dressing-semanal.md)
- `inac_novillo_tipo`: el Valor del Novillo Tipo de INAC (total, valor de la hacienda y valor agregado industrial) en
  USD por cabeza, 180 meses seguidos de 2007-01 a 2021-12. Medido el 24/12/2026: el `.xls` OLE/BIFF de 90.112 bytes
  trae las fechas como seriales de Excel y una cabecera de ocho filas; el total difiere ±1 USD de la suma de sus dos
  partes en 22 de 180 meses, y la serie tabular termina en 2021 (la página «Novillo Tipo 2.0» solo publica un PDF).
  `python -m uydatos.inac_novillo_tipo`. Las páginas de RHE bovinos y ovinos no tienen planilla: solo un iframe de
  PowerBI y un PDF.
- `inac_novillo_tipo_2`: el Valor del Novillo Tipo 2.0 de INAC (total, valor de la hacienda y valor agregado
  industrial) en USD por cabeza, 58 meses seguidos de 2022-01 a 2026-10. Medido el 24/12/2026: el `.xls` OLE/BIFF de
  83.456 bytes (sha256 `7edee755…`) trae las fechas como seriales de Excel y una cabecera de ocho filas; en 3 de los
  58 meses el total no cierra al centavo con sus dos partes por decimales de la fuente (−0,885 en 2022-05, +0,195 en
  2024-01 y −0,44 en 2025-07) y no se recalcula. El informe PDF actualizado el 15/12/2026 ya publica noviembre de 2026
  (2.207 USD/cabeza, hacienda 81 %, valor agregado industrial 19 %), pero la planilla medida llega hasta octubre
  (2.212). Los términos de INAC restringen la redistribución: el lector es local y no publica una URL con los datos;
  su licencia queda en `docs/licencias.json` como `null`. `python -m uydatos.inac_novillo_tipo_2`.
  [Medición](docs/2026-12-24-inac-novillo-tipo-2.md)
- `inale_precio_industria`: precio de venta de la industria láctea por leche equivalente (promedio, mercado
  interno y exportación) con el tipo de cambio, mes por mes de 2016-01 a 2026-10 (130 meses). Medido el
  24/12/2026: el archivo enlazado desde la página «precio en tambo» es el de precio de la industria
  (`Precios-por-litro-LE-Industria-revision-2018.xlsx`, 113.881 bytes, sha256 85cb7ae8…); la tabla está en la
  hoja `Listado Datos` con la cabecera en la fila 13 y la fecha en la columna B; hay celdas en pesos escritas a
  mano que no cierran con US$ × tipo de cambio (2021-04 interno: 22,76 en vez de 28,10) y no se corrigen.
  `python -m uydatos.inale_precio_industria`.
- `inale_poder_compra`: el índice de poder de compra de la leche de INALE (XLSX del sitio), en pesos y en dólares,
  con base marzo 2014 y marzo 2024. Medido el 24/12/2026: la hoja `Poder de Compra` trae 153 meses seguidos de
  2014-03 a 2026-11, cabecera en la fila 11, dos bloques lado a lado (columnas B–D en pesos y G–I en dólares) con
  cabecera idéntica y dos bases; los bloques difieren en solo 10 meses (máximo 0,0124). La URL cambia con el año y
  el mes de subida y se resuelve en la página; las hojas `ModelRiskDSN` y `ModelRiskSYS1` no se leen.
  `python -m uydatos.inale_poder_compra`.
- `catalogo.recursos` y `catalogo.origen`: una respuesta que no es un objeto JSON da `CatalogoInvalido` en vez de un
  `JSONDecodeError` suelto, que dejaba a `uydatos.verificar` sin escribir el informe de ninguna fuente.

## 0.22.17 — 2026-12-23

- `inia_grilla`: el último mes a medio publicar ya no hace rechazar el año entero. Los meses cerrados se leen
  como antes y el incompleto se declara en `meses_parciales`, sin completarlo ni interpolarlo; un mes
  incompleto que no es el último se sigue rechazando. Cierra #140.
- `sanciones.leer`: un archivo que no decodifica en cp1252 da `SancionesInvalido` en vez de un
  `UnicodeDecodeError`. Cierra #132.
- `espacios_culturales` entra al manifiesto: figura en los README y en `docs/cli.md`, y el control semanal lo baja y
  lo valida. Medido el 23/12/2026: 249 filas, el mismo archivo del 8/12. La Intendencia **no declara licencia** para
  este dataset, así que en `docs/licencias.json` queda en `null`. Cierra #127.
- `ose.ph_fuera_de_escala(filas)` identifica las filas de pH fuera de la escala 0–14, sin corregirlas ni
  rechazar el archivo: `leer()` y `resumen()` no cambian. Medido el 23/12/2026 sobre las 531.679 filas de
  `fisicoquimico.csv`: hay una sola, el **251,0 de Melo** del segundo trimestre de 2017. Cierra #141.
- `miem_electricidad`: generación de electricidad por fuente del Balance Energético Nacional (MIEM, Dirección
  Nacional de Energía), 61 años de 1965 a 2025 en GWh (fósil, biomasa, hidráulica, eólica, solar y total). Medido
  el 20/12/2026: el CSV de 2.581 bytes está en **latin-1** (`AÑO`), las celdas vacías de biomasa (35), eólica (43)
  y solar (49) son `None` y no cero, y XLSX, CSV y XML comparten el nombre del recurso. `python -m
  uydatos.miem_electricidad`. Cierra #128.
- `inia` lee las cinco estaciones de INIA-GRAS: además de Salto Grande (`sg`, sigue por defecto), Las Brujas
  (`lb`), La Estanzuela (`le`), Tacuarembó (`tb`) y Treinta y Tres (`tyt`), con `estacion=` en Python y
  `--estacion` en la línea de comandos. Medido el 23/12/2026: ninguna serie tiene huecos de fechas, pero
  **Tacuarembó trae las temperaturas vacías hasta septiembre de 1986** y Treinta y Tres la lluvia hasta julio de
  1972, así que cada normal arranca en el primer año completo en las tres columnas (`periodo_normal()`). El
  control semanal lee las cinco. Cierra #148.
- `python -m uydatos.fuentes licencias` lee del catálogo el proveedor y la licencia de los 39 datasets
  del manifiesto y, con `--baseline docs/licencias.json`, dice qué cambió. El trabajo de los lunes lo
  suma a su resumen. Medido el 21/12/2026: los 39 declaran `odc-uy`.
- `bps_valores` y `bps_observatorio` salen del control semanal (`SIN_VERIFICAR`). Leído el 21/12/2026: los
  términos de BPS (https://bps.gub.uy/uso_internet) prohíben cualquier mecanismo automático de consulta o
  extracción de datos, y el control de los lunes es eso. Los lectores siguen andando, y su `descargar()` lo
  advierte. Vuelven al control si BPS lo autoriza.
- `funcionariado_im`: datos del funcionariado activo de la Intendencia de Montevideo por año (CKAN), en dos
  tablas: demográficos (sexo y franja etaria) y vínculos (dependencia, escalafón y régimen). Medido el
  21/12/2026: demográficos 2026 tiene 198 filas (6.726 bytes) y vínculos 3.817 filas (301.581 bytes), ambos de
  2026-01 a 2026-11; los totales mensuales de las dos tablas no coinciden (2026-01: 7.977 contra 7.998), el año
  y la tabla se descubren por el nombre del recurso y `cod_dependencia` se devuelve como texto. Cierra #135.
- `ine_ippn`: el Índice de Precios al Productor de Productos Nacionales del INE (Nivel General y 60 códigos CIIU
  Rev. 4: tres secciones, 23 divisiones y 34 agrupaciones), base octubre 2024 = 100, con 26 meses de 2024-10 a
  2026-11 medidos el 18/12/2026. Medido: **cuatro meses vienen como texto** (`Oct-24`, `Nov-24`, `Dic-24`, `set-26`)
  y el resto como fecha de Excel; los códigos del encabezado traen relleno de espacios (`'A           '`); y la
  división `26` y la agrupación `26x` traen `"(s)"` de secreto estadístico en las 26 filas, que se devuelve como
  `None` y no como cero. Cierra #110.
- `mtop_omnibus`: horarios de ómnibus interdepartamentales e internacionales de la DNT (MTOP), 8.300 filas y
  58 empresas en el CSV de 1,3 MB. Medido el 19/12/2026: viene en cp1252 (`Bº. LAS FLORES`, `EL NORTEÑO`),
  `Id.Turno` se repite en las paradas de un mismo servicio (1.203 valores distintos, hasta 18 filas por turno),
  `Recorrido` y `Dias` son listas separadas por coma (`Fe` = feriados en 5.940 filas) y 53 filas tienen destinos
  internacionales. Filtra por empresa, departamento de origen o destino, lugar intermedio y día o feriado sin
  deduplicar. `python -m uydatos.mtop_omnibus`. Cierra #121.

## 0.22.16 — 2026-12-21

- Publicación: `publicar.yml` construye y publica en dos jobs (el permiso `id-token: write` queda solo
  en el que publica, que no corre código del repo), en el entorno `pypi`, con atestaciones PEP 740 y
  las acciones fijadas por SHA; Dependabot propone los SHA nuevos. La licencia pasa a expresión SPDX
  (`license = "MIT"`, PEP 639). El sdist lleva una lista cerrada de archivos: medido el 18/12/2026,
  empaquetaba todo lo que `.gitignore` no nombra, incluso carpetas sin trackear. Suma `SECURITY.md`.
- `python -m uydatos origen <lector> [argumentos]` imprime la nota de origen de un lector (proveedor,
  licencia y su URL), leída de la fuente en el momento. Sin argumentos lista los lectores que la leen (30 hoy);
  si la fuente no declara licencia, lo dice. Hasta ahora ninguna orden mostraba la licencia.
- Nota de origen: el sello de `procedencia` suma `proveedor`, `licencia` y `licencia_url`, que es lo
  que la Licencia de Datos Abiertos de Uruguay pide citar junto al conjunto. `catalogo.origen(dataset)`
  los lee de `package_show`, por dataset y sin traducir (`notspecified` se devuelve tal cual; lo que
  falta queda en `None`). Medido el 18/12/2026: los 30 datasets que usan los lectores declaran
  `odc-uy`.
- Trece lectores que bajan de un CKAN (`ose`, `ose_reservas`, `ose_consumo`, `espacios_culturales`,
  `efluentes_im`, `lluvia_montevideo`, `playas_montevideo`, `residuos_playas_im`, `aliviaderos`,
  `limnigrafos`, `tanques_im`, `diea_tierra`, `inia_grilla`) suman `origen()` y su `sello()` acepta
  `origen=`. Sin él, el sello queda igual que antes y no sale a la red por la licencia. Medido el
  18/12/2026: el CKAN de OSE declara `dag-uy`, no `odc-uy`, y
  `intendencia-montevideo-espacios-culturales` no declara licencia.
- Diez lectores del catálogo nacional que no tenían sello propio (`ancap`, `ancap_ventas`, `compras`,
  `elecciones`, `inia`, `inumet`, `parlamento`, `sanciones`, `ursea`, `mides`) suman `sello()` y
  `origen()`. Los que leen varios datasets piden la clave (`ursea.origen("ex_planta")` lee el dataset
  de ANCAP) y rechazan una clave desconocida antes de salir a la red. `senaclaft_pep` y `rupe`
  consultan el datastore sin bajar copia: suman solo `origen()`.
- `polen` y `arroyos_montevideo` suman `origen()` y su `sello()` acepta `origen=`.
- Fuentes fuera del catálogo: `limites`, `indec` y `presupuesto_montevideo` suman `origen()` y `sello()`.
  Medido el 21/12/2026: el WFS de IDEuy declara la Licencia de Datos Abiertos, el CKAN de la Intendencia
  declara `dag-uy` y la API de series de Argentina declara Creative Commons Attribution 4.0 para el IPC.
  Las demás fuentes no declaran licencia y su sello queda en `None`. BCU, IMPO y BPS publican términos
  restrictivos, y los de BPS prohíben la extracción automática. Detalle en
  `docs/2026-12-21-licencias-medicion.md`.
- Marca de transformación: el sello suma `transformacion` (`None` en el sello de una copia) y
  `procedencia.transformado(sello, como)` devuelve un sello nuevo que dice qué se calculó, encadenando
  si ya había otra. `como_linea` lo muestra como `transformado: ...`. La licencia pide mencionar los
  cambios. `presupuesto_montevideo.ingresos_gobierno_nacional` es la primera cifra que lo usa.
- `parlamento_comisiones.origen(que, camara)` lee la licencia del catálogo para `comisiones` y `citaciones`:
  el catálogo publica esos mismos endpoints con `odc-uy`, un dataset por cámara. La ficha, la citación, los
  asuntos y las actas se leen del sitio, cuyo aviso reserva todos los derechos, y `origen()` los rechaza
  en vez de prestarles otra licencia.
- `verificar`: `opp_fdi` pasa a pendientes con motivo escrito. Medido el 15/12/2026: el tablero del FDI de la
  OPP empezó a responder **403 Forbidden** a los pedidos desde fuera de Uruguay (el 14/12 respondía 200; ver
  PR #75), así que no se puede verificar desde el CI. Queda fuera del control semanal hasta que la OPP vuelva
  a responder; la línea de base se agrega corriendo el verificador desde una conexión uruguaya.
- `arroyos_montevideo`: el monitoreo de calidad de agua en los arroyos de Montevideo (Intendencia), 1.146 filas de
  2012-01-04 a 2026-07-29. Medido el 18/12/2026: **el CSV trae 32 de los 65 puntos de la ficha**, no declara
  unidades, `nombre_arroyo` es el curso principal de la cuenca (4 valores), el ISCA viene calculado pero falta en
  380 filas (el lector no lo calcula) y valores como `sst` = 25 se repiten sin marca (903 de 1.092). Último dato de
  hace casi cinco meses. `python -m uydatos.arroyos_montevideo`. Cierra #73.
- `polen`: polen y esporas de hongos en el aire de Montevideo (Intendencia y Facultad de Ciencias), 2.016 filas de
  2023-03-13 a 2026-12-10 en 4 CSV anuales. Medido el 18/12/2026: **los umbrales bajo/medio/alto sí están en el
  metadato** (el issue decía que no) y los 4.154 niveles publicados comprobables coinciden con ellos; la columna
  `otras` cambia de significado por fila (se lee por nombre de taxón), una celda vacía no es cero, cada fecha cubre
  una ventana de 24 a 144 h con huecos de hasta 158 días, y el `nivel` de la fila no siempre es el máximo de sus
  grupos. Repite el aviso de la Facultad en cada resultado. `python -m uydatos.polen`. Cierra #53.

## 0.22.15 — 2026-12-18

- `presupuesto_montevideo`: lee y verifica el ZIP del balance 2025 de la Intendencia. Conserva
  importes decimales con signo y separa ingresos de egresos. `ingresos_gobierno_nacional()` calcula
  el subtotal de tres cuentas (3.151.084.614 UYU recaudados en la copia cotejada) y solo lo marca
  como conciliado cuando el ZIP coincide por SHA-256 con la copia comparada con la Rendición.
  No suma un total general ni equipara ejecución con pago.
- `compras.descargar`: un directorio como destino se rechaza antes de consultar el catálogo.

- **Tests generativos de RUT, BCU y OSE:** se incorporan las 37 propiedades de `exp/uydatafuzz`
  como tests activos, sin xfail. Hypothesis se instala solo con el extra `test`; el paquete base
  sigue sin dependencias. El CI y los comandos de contribución usan ese extra.
- `efluentes_im`: las 6.803 muestras de efluentes industriales de Montevideo (2013 a noviembre de 2026) de la
  Intendencia, de los 86 CSV de la fuente. Medido el 18/12/2026: **según el metadato oficial, un `<0,5` se completa
  con `0,5` y un metal «No detectable» con `0`**, así que un número no siempre es una medición exacta y un `0` en un
  metal no es concentración cero (en 1.572 a 2.236 filas según el metal). El esquema cambió 12 veces (30 a 35
  columnas), hay archivos en cp1252 y en UTF-8, con texto roto grabado en la fuente y con un `º` doble-codificado;
  los decimales vienen con coma y con punto, hay tres formatos de fecha y 70 celdas que no son números. Los
  encabezados se reconocen por contenido, los valores imposibles (un pH de 26,1) se marcan sin romper la lectura y
  **no se deduplican** las 27 claves repetidas del consolidado (son muestras distintas). Cierra #83.
- `aliviaderos`: los tres sensores de nivel de Punta Carretas (`Marea`, `Este` y `Oeste`) de la vista de 24 h y de los
  cinco años (2022 a 2026), sobre `niveles_im`. **No es un registro de descargas**: la fuente no dice cuándo hubo
  una y ninguna función lo afirma. Medido el 18/12/2026: `Marea` dejó de reportar en 2026 (98,7 % de vacíos de julio
  a diciembre; toda `null` en la vista de 24 h), 2024 tuvo un corte parcial en los tres sensores, 9 instantes
  traen dos valores distintos (se anulan y se cuentan, no se elige uno) y 2026 trae 57.593 repetidos (56.715 son
  lecturas vacías de `Marea`). La URL de la vista tiene un error de tipeo en el catálogo (`?format?csv`) y
  devuelve JSON: se corrige. Cierra #78.
- `niveles_im`: `repetidos_distintos="anular"` (un instante con dos valores distintos queda vacío y se cuenta, con
  ejemplos), `reparar_url`, `sin_valores` (sensores sin una sola lectura con valor) y `cambio_reciente`, compartida
  con `limnigrafos`.
- `limnigrafos`: el nivel de agua de las dos estaciones de limnígrafos de la Intendencia (`Amezaga` y `Ejido y La
  Paz`), de la vista de 24 h y de los cinco años (2022 a 2026), sobre el núcleo `niveles_im`. Medido el
  18/12/2026: el «cero» de cada estación es un piso, y el de `Ejido y La Paz` cambió de 2,70 a 2,47 en 2025 (su
  nivel no se compara entre esos períodos); hay años enteros con una línea plana (`Ejido y La Paz` en 2023 y 2024,
  `Amezaga` en 2025) y huecos de hasta 48,9 días. `cambio_reciente()` compara cada estación **consigo misma** y no
  dice «sube» ni «alerta». Cierra #72.
- `niveles_im`: un instante repetido con un valor y un vacío se resuelve a favor del valor (tres casos reales en
  2022); dos valores distintos siguen rechazándose. `resumen()` lista las estaciones `constantes`.
- `tanques_im`: se corrige la inferencia de la zona horaria, que estaba escrita al revés: la hora **parece**
  local, pero no está confirmada (en UTC la última lectura tendría 3,5 horas, no sería «del futuro»).
- `tanques_im`: nivel de los siete tanques de saneamiento de Montevideo (Cufré, Diamantis, Goes, Liceo 26,
  Matteotti, Quijote y Viera) de la Intendencia, de la vista de 24 h y de los semestres, leídos en streaming
  (un semestre son 47 MB y 853.000 filas). Medido el 18/12/2026: **un `0` no es «tanque vacío»** (Viera marca 0 en
  todas sus lecturas del semestre, Matteotti en todas menos 15, Diamantis en el 39 %) y la fuente no dice si es un
  sensor sin señal; la unidad no está declarada (no hay metadato) y la hora es local por inferencia; hay dos niveles
  negativos (-2,52 y -0,04), 4.169 vacíos y siete repetidos idénticos. `niveles_im` es el núcleo común, que
  reutilizarán `limnigrafos` y `aliviaderos` (mismo esquema). Cierra #88.
- `lluvia_montevideo`: la red de pluviómetros de la Intendencia (18 estaciones, 471.960 lecturas de 2026-09 a
  2026-12-15 medidas, más la vista de 24 h). Medido el 18/12/2026: **el valor es un acumulado diario que se
  reinicia a las 00:00, no una lectura por intervalo**; sumarlo da de 592 a 4.884 contra 27 a 34 mm de INUMET, y
  el total de un día es su máximo (`totales_diarios()`). El metadato no declara la unidad ni esto; la lectura de
  las 00:00:00 es el cierre del día anterior y hay reinicios de equipo a mitad de día que vuelven el total una cota
  inferior. Los años 2019 a 2023 son `.rar` y no se leen. No es dato oficial: lo es INUMET. Cierra #77.
- `residuos_playas_im`: kg de residuos retirados por mes en cada playa de Montevideo (1.162 filas de 2023-01 a
  2026-11), de la Intendencia. Medido el 18/12/2026: hay tres (mes, playa) repetidos que **no se suman**, porque
  en dos de ellos uno de los valores es idéntico al del mes anterior (parece una copia sin pisar) y en el tercero
  una fila es un `0`; la regla es una inferencia y las filas descartadas se devuelven. `kg` es una estimación por
  cantidad de bolsas. Solo 17 de las 25 playas coinciden por nombre con `playas_montevideo`: `clave_agua()` da
  la equivalencia, con las dos dudosas aparte. Cierra #90.
- `playas_montevideo`: los análisis del agua de las 21 playas de Montevideo (22 puntos, 27.722 muestras desde
  2011-01-02) y las medias geométricas de enterococos y coliformes, de la Intendencia. Medido el 18/12/2026:
  `Pocitos` tiene dos puntos; una celda vacía es no medido (la temperatura falta en el 66 %); `cianobacterias`
  es texto (`Ausencia`/`Presencia`/`Espuma`); `Representativo` es una muestra sin lluvia en las 24 h previas;
  en las medias de coliformes el nombre de la playa no es una clave confiable (`Buceo`/`Playa Buceo`, y una
  fila de `PPB` que dice `La Colorada`) y 20 claves vienen repetidas. No dice «apta»: la fuente no publica la
  habilitación y los enterococos, según su metadato, no sirven para contralor. Cierra #39.
- `red.bajar` corta una bajada que gotea bytes (menos de 2 KB/s durante 60 s) y la reintenta: el timeout de socket solo
  detecta silencio total, no un servidor lento. Medido: `ckan-data.montevideo.gub.uy` rinde ~50 KB/s. Parte de #36.
- docs/2026-12-17-im-medicion.md: lo medido en las fuentes de la Intendencia de Montevideo antes de escribir sus lectores (columnas, codificación, huecos, soporte de Range) y diez correcciones a los issues que las describían.

- `red.bajar` retoma una bajada cortada desde el byte recibido (`Range` + `If-Range` con el ETag o
  Last-Modified de la primera respuesta) en vez de empezar de cero. Si el servidor ignora el `Range`, o el
  archivo cambió entre intentos, rebaja entero; un 206 que no empieza donde quedó el parcial se descarta. Un
  destino que es carpeta ya falla antes de bajar nada (#57). Medido: los CKAN de la Intendencia y de OSE ignoran Range, así que ahí se rebaja entero; es parte de #36, no lo cierra.
- `registro`: un lector se declara en su propio módulo (`REGISTRO`, y `verificar_fuente` o
  `SIN_VERIFICAR`) y entra solo al manifiesto, al informe semanal y a `python -m uydatos`. Medido el
  17/12/2026: un lector nuevo tocaba cinco archivos centrales y dos lectores en paralelo chocaban en
  los cinco. `fuentes.FUENTES`, `verificar.VERIFICAR`, `verificar.PENDIENTES` y `LECTORES` conservan
  nombre y forma; las tablas centrales siguen valiendo para los lectores sin migrar. Migrados de
  prueba: `ancap`, `ibge` y `semanas`. Ver `docs/plantilla-lector.md`, punto 8.
- `opp_fdi` rechaza una alícuota «NaN» o «Infinity», que `float()` aceptaba.
- `red`: los fallos de red salen como `red.ErrorDeRed`, con el estado HTTP en `.codigo` (`None` si no
  hubo respuesta: DNS, corte, lectura truncada o respuesta vacía). Un 404 (la dirección cambió) y un
  503 (la fuente no responde ahora) eran el mismo `OSError` y solo se distinguían leyendo el mensaje.
  Hereda de `OSError` y los mensajes no cambian: un `except OSError` existente sigue valiendo.
- `ose_consumo`: consumo de agua potable en m3 y conexiones de agua y saneamiento por departamento y
  tarifa, de los tres datasets del CKAN propio de OSE (consumo de 2017-01 a 2026-11; conexiones de
  2019-01 a 2026-11), con sus metadatos oficiales de unidad y significado de cada conteo. Medido el
  17/12/2026: el consumo trae siete valores negativos y dos ceros; las conexiones agregan la tarifa
  «Otros»; saneamiento no publica Montevideo; «fecha_foto» es el día de extracción, no el mes de
  referencia. Ver `docs/2026-12-17-ose-consumo.md`.

## 0.22.14 - 2026-12-14

- `arce_adjudicaciones`: las adjudicaciones del año en curso, que el archivo anual de `compras` no trae
  hasta que el año termina (no hay «Compras 2026»; en 2025 faltan cinco intendencias). Lee el RSS de
  publicaciones de adjudicación por `inciso` y rango de fechas, la página de detalle de cada compra
  (estado, monto total, participantes e ítems con adjudicatario, cantidad y unidad) y la lista de incisos.
  Medido el 14/12/2026: el RSS corta en 1.000 sin avisar, una vigilancia figura por $ 361,45 que es
  1,00 HORA, y un proveedor extranjero no trae RUT. Ver `docs/2026-12-14-arce-adjudicaciones.md`.
- `opp_fdi`: la cartera de proyectos del Fondo de Desarrollo del Interior por departamento y año, del
  tablero de ejecución de la OPP (código, nombre, categoría, estado, financiamiento, certificado, saldo y
  certificaciones por mes). No hay dataset en el catálogo. Medido el 14/12/2026: 239 proyectos en 2026;
  un departamento o año sin datos devuelve una página válida con todo en 0 y se rechaza; un mes que no
  terminó cuando se bajó la copia viene en 0 y se devuelve `None`: cuenta la fecha de la copia en hora de
  Montevideo, no la de quien lee, así que la misma copia se lee igual en enero. Se validan las cabeceras
  completas: certificado y saldo cruzados se rechazan. Ver `docs/2026-12-14-opp-fdi.md`.

## 0.22.13 - 2026-12-14

- `ideuy.misma_calle` ya no acepta una calle por compartir una sola palabra ("JULIO DELGADO" por
  "18 DE JULIO"): las palabras de una tienen que estar todas en la otra y, si la calle pedida tiene
  fecha, el día coincide y la respuesta no trae palabras de más. Una respuesta más corta ("JULIO" por
  "Julio Delgado") se sigue aceptando.
- `geocodificar` avisa cuando, sin `localidad`, las respuestas v0 de la calidad elegida caen en varias
  localidades. No es una comprobación completa: que no avise no garantiza que la dirección sea única, y
  una esquina resuelta por v1 no se revisa (#61).

## 0.22.12 - 2026-12-13

- **`parlamento_comisiones`:** las comisiones de Senado y Diputados: citaciones por rango (con las anuladas
  marcadas) y su orden del día, asuntos a estudio, correo y días de reunión, y las actas con sus asuntos
  entrados y tratados. A quién recibió una comisión queda en texto libre del acta; el export JSON no lo trae.

## 0.22.11 - 2026-12-13

- **`arce_llamados`:** los llamados vigentes de compras del Estado con su plazo, desde el RSS de ARCE, de
  todo el Estado o de un inciso. Un llamado sin plazo legible rechaza el archivo. ARCE responde 403 a un
  `User-Agent` con la URL del proyecto, así que este lector manda el nombre y la versión; `red.bajar`
  acepta `cabeceras`.
- **`senaclaft_pep`:** si una cédula figura en la lista de Personas Expuestas Políticamente. Normaliza
  puntos y guion antes de preguntar (con ellos el filtro del catálogo da cero filas) y rechaza si la lista
  cambiara de formato. Solo contesta por una cédula dada.
- **`rupe`:** si un RUT o una cédula figura en el registro de proveedores del Estado, y con qué estado, en
  el último mes publicado.
- **`catalogo` rechaza con su propio error una respuesta que no es JSON** (CKAN en mantenimiento contesta
  200 con HTML). Salía como `JSONDecodeError` y cortaba `verificar` entero.

## 0.22.10 - 2026-12-13

- **`capas` y `limites` rechazan una geometría sin coordenadas con su propio error.** Salía como `ValueError: min() arg is an empty sequence`, que un consumidor que atrapa `DatosInvalidos` no veía.

## 0.22.9 - 2026-12-13

- **`dgi_tasas`:** lector de las tasas de interés mensuales de la DGI (mora Art. 94, facilidades Art.
  33 y reducida) desde la tabla HTML de su página de datos. Medido el 13/12/2026: las tres series
  traen enero a diciembre de 2026 (mora 1,00 → 0,80; facilidades 0,80 → 0,70; reducida 0,90 → 0,70),
  con la vigencia como texto «01 al 31.01.2026» y coma decimal; el `?date=` de la página se ignora y
  la historia solo está en los `.ods`, que este lector no lee y declara.
- **`bps_observatorio`:** lector del Observatorio del BPS («BPS en Cifras»). La API JSON del tablero
  (POST, sin clave) se midió el 13/12/2026: `menu` trae 91 nodos (16.000 bytes, sha256 `05d008f9…`),
  `panel` 12 paneles con sus bloques y `instancia_de_indicador` el indicador en `_source`; de los 118
  bloques de los paneles, 16 devuelven datos y el resto lista vacía, así que el lector devuelve `None`
  en vez de inventar filas. Los valores de `datos` son heterogéneos (entero, texto, `None`) y no se
  convierten; `pagina` no siempre pagina (la 2 del bloque 2 viene vacía) y el menú trae días
  conmemorativos que no se filtran.
- **`impo_normas`:** lector del API de datos abiertos de IMPO. Recupera una norma por tipo, año y
  número (`/bases/{tipo}/{nro}-{anio}?json=true`) y devuelve su metadata y el texto de cada
  artículo. Medido el 13/12/2026 con la ley 19.850/2019 (1.149 bytes, sha256 `d0808c14c938…`): el
  JSON es `ISO-8859-1` y un número inexistente contesta `200` con HTML, así que el lector rechaza
  por el cuerpo y no por el código. La búsqueda por texto ya no existe como JSON (`/bases/search`
  redirige a Google CSE y `/bases` es HTML): buscar sigue en `parlamento`, y este lector lo
  complementa con el texto oficial.

## 0.22.7 - 2026-12-13

- **`capas`: once capas geográficas oficiales en GeoJSON.** Cuencas hidrográficas de nivel 1 a 5, áreas protegidas, playas, planos de balnearios, cursos de agua navegables, lagunas públicas y asentamientos irregulares. Medido el 2026-12-13 (ver `docs/2026-12-13-capas-geograficas.md`). La capa de balnearios son planos de fraccionamiento y trae nombres de propietarios y agrimensores: no se piden al servidor. Los asentamientos son de 2014 y sus departamentos salen del código del INE, porque el texto viene mal codificado.

## 0.22.6 - 2026-12-13

- **`ine_ech`: la tasa de desempleo por área geográfica de la ECH (ECH0013).** Medido el 2026-12-13 sobre el XLSX del INE (3.550.161 bytes, sha256 `12778e5d…b81d4a`, una hoja, 452 filas): cinco áreas (total país, Montevideo, interior, localidades de 5.000 o más habitantes y localidades pequeñas o rurales), mensual de 2006-01 a 2026-10, trimestral y anual. El lector devuelve las tres frecuencias separadas, conserva la etiqueta original del trimestre y las 22 notas de revisión, y deja los períodos sin valor en `sin_dato` en vez de interpolarlos. La hoja declara 16.384 columnas: una lectura sin tope pide 1,8 GB y mata el proceso (medido), así que se leen 32 y se rechaza un dato fuera de las cinco áreas. Un año salteado, un mes repetido, un trimestre con otro año, una tasa fuera de 0–100 o una etiqueta desconocida rechazan el archivo con la fila y el valor.

## 0.22.5 - 2026-12-10

- **`espacios_culturales`: bibliotecas, museos, teatros y parques de Montevideo, con `cerca_de()`.** Medido el 2026-12-10 sobre el CSV de la Intendencia (249 filas, 11 columnas, coordenadas en grados y todas dentro de Montevideo, recurso del 2026-12-08). El 73% son «espacios descentralizados» (183 de 249), así que `cerca_de` filtra por tipo y rechaza un tipo inexistente diciendo cuáles hay. Rechaza columnas distintas, filas de otro ancho, filas sin coordenadas y puntos fuera de Montevideo, siempre con el número de fila. No trae agenda ni horarios.

## 0.22.4 - 2026-12-10

- **`revisiones.revisadas` lee la clave y las filas como `comparar()`.** Medido el 2026-12-09: una fila con menos
  columnas que el encabezado reventaba con `IndexError` y una con más pasaba sin aviso; ahora las dos son
  `RevisionInvalida` con el archivo y la fila. La clave no se recortaba, así que `A1 ` y `A1` salían como una fila
  borrada y una nueva y la revisión del valor se perdía, y un duplicado que solo difería en espacios no se rechazaba;
  ahora la clave se compara sin los espacios de los bordes. Las filas sin clave se saltean y se cuentan en el campo
  nuevo `sin_clave`, en vez de compararse entre sí o rechazarse como repetidas. Las dos funciones usan el mismo
  índice por clave, así que en `revisadas()` también cambian dos cosas visibles: la clave repetida se informa como
  en `comparar()` (`<archivo> fila N: clave repetida (...)`), y la cantidad de columnas se valida antes que la clave,
  de modo que con una fila corta y una clave repetida en el mismo archivo el rechazo nombra la fila corta. Las claves
  de `mayores` salen sin los espacios de los bordes.
  Los números de fila de los rechazos, en las dos funciones, son los del archivo: antes se contaban
  sobre las filas ya filtradas y una línea en blanco los corría. Una fila sin ningún valor (línea en
  blanco o `;;`) se sigue descartando antes de cualquier control: no se rechaza ni se cuenta en
  `sin_clave`.

## 0.22.3 - 2026-12-09

- **`dinagua.serie` acepta `variable` y `proveedor`.** Una estación que figura como nivel y como caudal, o con el mismo nombre en dos proveedores, devolvía la primera por orden alfabético sin avisar; con `variable` y `proveedor` se elige cuál, y el resultado trae `variable`. Sin esos filtros sigue la selección automática de la primera coincidencia. Además `%` y `_` del texto buscado se tratan como texto literal y no como comodines de LIKE.

## 0.22.2 - 2026-12-09

- **Los cuatro hallazgos menores que quedaron abiertos al publicar la 0.22.0.**
  - `hojas`: un XLSX con la firma correcta y el ZIP roto, o un `.xls` con el OLE2 corrupto, es `HojasInvalido` y no
    `BadZipFile`/`CompDocError`; todos los lectores de planillas lo traducen a su propio rechazo y la verificación de
    fuentes registra la fuente como rechazada en lugar de cortarse.
  - `dinagua.cerca_de` rechaza coordenadas que no son coordenadas (`NaN`, infinito o fuera del planeta) en vez de
    devolver estaciones en el orden de entrada con distancias `NaN`.
  - `impo_valores` exige que cada tabla de año traiga alguna columna del CRA: una tabla con mes, UR y URA pero sin
    coeficiente devolvía filas sin el dato sin avisar.
  - `impo_valores ver` muestra la moneda de cada monto (`$` o `N$`) y un guion cuando la fuente no publicó el valor;
    1975 mezcla las dos monedas y antes salían como números sueltos.

- **`dinagua`: la serie propia, porque la API trae seis días y no tiene historia.** `acumular()` suma a un SQLite lo
  que trae cada copia de `/api/datos` sin repetir lo que ya estaba; una lectura que llega distinta para un instante
  guardado reemplaza a la anterior (el posterior es la corrección) y queda en la tabla `revisiones` con lo que decía
  antes, y los días sin ninguna lectura entre la primera y la última salen como `huecos`, sin rellenar. La identidad de
  la estación es variable, proveedor, id y nombre: `Fray Marcos` de DINAGUA y de `cessQ` son dos. El esquema usa
  `WITHOUT ROWID` y el instante como entero `AAAAMMDDHHMM`: medido sobre seis días (44.854 lecturas), 6,2 MB con la
  tabla normal contra 2,4 MB así, que a un año son ~165 MB. `capturar()` baja y acumula en un paso (es lo que corre a
  diario) y `python -m uydatos.dinagua capturar|serie` lo hace desde la línea de comandos. Una estación que cambia de
  unidad rechaza la captura entera: la transacción no deja nada a medias.

## 0.22.1 — 2026-12-09

- **`revisiones.revisadas` ya no pierde un cambio con `nan` o `inf`.** `_numero()` aceptaba
  `float("nan")` e `float("inf")`; después `abs(delta) > tolerancia` daba falso para `nan`, así que
  un valor que pasaba de `nan` a un número —o dos copias con `inf`, cuyo delta es `nan`—
  desaparecía sin contarse ni en `revisadas` ni en `no_numericas`. Ahora un valor no finito no es
  número: la fila se cuenta en `no_numericas`, que ya era el lugar de los valores que no se pueden
  restar. **Compatibilidad:** `no_numericas` puede subir donde antes no marcaba nada; `revisadas`
  no cambia para valores finitos.
- **`revisiones.desde_json` avisa cuando las columnas cambian de orden.** Comparar por conjuntos
  decía «sana» a una fuente que reordenó columnas, mientras `comparar()` rechaza ese mismo cambio
  porque compara por posición. Ahora va en `columnas` con `{"nuevas": [], "idas": [], "orden":
  true}` y `markdown()` lo escribe como «mismo juego en otro orden». **Compatibilidad:** campo
  nuevo; los casos de columnas agregadas o quitadas no cambian.
- **Corpus de fallos** (`docs/fallos.json`): once defectos reproducibles con categoría, lector,
  origen, contrato, esperado, test, comando y limitaciones, y `tests/test_corpus_fallos.py` como
  guarda de los punteros y del comando exacto. Dos tests se endurecieron para que el corpus no
  prometa de más: la trampa de INUMET comprueba el contenido de la fila que sobrevive y los precios
  de referencia de compras afirman tres grupos exactos.
.22.0 - 2026-12-09

- **`dinagua`: nivel y caudal de los ríos de todo el país y las reservas de OSE.** Lee la API del
  Observatorio Hidrológico (`/api/datos` y `/api/reservas`): 106 estaciones de nivel y 62 de caudal de seis
  proveedores (DINAGUA, CTM, UTE, ANA, INA, OSE) y `cessHQ` y `cessQ`, que la fuente no explica. Es la única fuente que cubre
  los ríos Negro, Santa Lucía, Cuareim, Tacuarembó y Yí y los embalses. Trampas medidas el 09/12/2026 y
  declaradas: una estación llega **partida en trozos de un día que se repiten** (1.033 series son 168
  estaciones; 803 lecturas repetidas, 3 con valor distinto, todas del proveedor `cessQ`, y gana el trozo
  posterior); **`-999.0` es sin dato** y devuelve `None`; la altura **no es comparable entre estaciones**
  porque el cero cambia; ninguna estación se llama «río Negro». No lee las secciones `estadoHidrologico*`,
  `escorrentia` ni `cuencas`: su `ultima_fecha` es de 2025 para un mes de 2026 y no declaran qué significa cada
  categoría. Solo trae unos 6 días: no hay historia.
- **`inumet_avisos`: los avisos meteorológicos vigentes de INUMET.** Lee el JSON de
  `inumet.gub.uy/tiempo/avisos`. El texto viene escapado dos veces (`&nbsp;` hace de separador de párrafos) y se
  devuelve ya limpio y partido en `parrafos`; `active` llega como texto; `due_date` no trae hora. No deduce zonas,
  umbrales ni colores que la fuente no declara. Una lista vacía es «sin avisos», no un error.
- **`bcu`: la unidad reajustable (código 9900).** Vale lo mismo todos los días de un mes, fines de semana
  incluidos (noviembre de 2026: 30 días a 1948,97, igual que IMPO), y el BCU publica el mes entero por
  adelantado: el 09/12/2026 ya traía todo diciembre (1951,01) cuando IMPO no tenía esa fila.
- **`impo_valores`: la UR, la URA y el CRA mes por mes desde agosto de 1974.** Lee `impo.com.uy/valores` (53 tablas
  HTML). Trampas medidas el 09/12/2026 y declaradas: 3 celdas sin `</td>` y 11 sobrantes (se cierran como un
  navegador, y una fila que no da el ancho se rechaza); la página es `iso-8859-1`; las columnas se identifican por
  su encabezado porque 1974 tiene dos CRA; **9 celdas con typos de la fuente** (`$ 1,198,81`, `N$ 11.313.98`, un CRA con
  dos coeficientes y `(1)`) salen `None` y se listan en `anomalias`; **antes de 1993 los valores están en `N$`** y no
  se convierten (`ur_moneda`, `ura_moneda`); una celda puede traer dos decretos; y el decreto de la URA va
  corrido un mes del de la UR. **El CRA no siempre es el cociente del IPC**: desde febrero de 2023 coincide (46 meses),
  antes 253 de 622 meses difieren y entre 2018 y 2022 hasta 0,03; se devuelve el publicado, nunca recalculado.
- **`ine_ipc`: el IPC del INE desde julio de 1937 (1.073 meses seguidos).** Lee la planilla del sitio del INE y no
  los espejos del catálogo, congelados desde hace años. Base octubre 2022 = 100 en toda la serie (1937 vale
  1,6e-7); un mes que falta, repetido, no positivo o con una variación publicada que no coincide con la del índice
  rechaza la lectura. `cociente()` rechaza un mes fuera de la serie en vez de estimarlo.
- **`dgi_vencimientos`: el calendario general de vencimientos de la DGI, con sus prórrogas.** Lee la página
  «Vencimientos 2026. Calendario general actualizado» (28 ordinales, 23 tablas). Trampas medidas el 09/12/2026 y
  declaradas: las tablas mensuales dicen «22» y el mes está en la columna; **el `data-title` de CEDE y NO CEDE está
  corrido una columna** (enero viene rotulado «Dígitos»), así que se lee por posición de la cabecera; **el asterisco
  es una prórroga** con su resolución (`956/2026`) y se reinicia en cada ordinal; el mes de la columna es el del
  vencimiento y no el del período; los rangos y las cuotas salen con `fecha: None` y su texto. Las 181 fechas únicas
  caen en día hábil y ninguna en feriado, que es el control que valida la lectura. La página no trae fecha de
  actualización.
- **`bps_valores`: el salario mínimo, la BPC, la BFC y la UR del BPS, mes por mes.** Lee el endpoint de la página
  «Valores históricos» del BPS (`getValoresHistoricos`): el salario mínimo vale 25.383 desde julio de 2026, la BPC
  6.864 desde enero. Trampas medidas el 09/12/2026 y declaradas: **un año sin datos devuelve la tabla actual sin
  error** (el salario mínimo de 1991 sería el de 2026) y la respuesta dice qué año tiene seleccionado, que se
  compara con el pedido; se verifica también el indicador que dice ser; **el servidor responde gzip sin que se lo
  pidan**; `anio=0` es «Todos» y trae la historia entera en una llamada; antes de 1993 los valores están en `N$` y no
  se convierten. **La UR del BPS y la de IMPO difieren en 8 de 405 meses** (septiembre de 2004: 242,88 contra 202,18):
  no se decide cuál vale. La UR de diciembre de 2026 solo está en el BPS y en el BCU.
- **`diea_tierra`: el precio de la tierra de DIEA, compraventas y arrendamientos por departamento y semestre.**
  Lee los XLSX de los datasets `mgap-serie-precio-de-la-tierra-compraventas` y `-arrendamientos` (operaciones de 10 o
  más hectáreas, de la DGR). Cruzado con el comunicado «Arrendamientos 2025» del MGAP: los totales (2.831 contratos,
  900.696 ha, USD 133/ha al año) y los 18 departamentos coinciden. Trampas medidas el 09/12/2026 y declaradas: **el CSV
  de compraventas no trae la columna del departamento** (911 filas de 19 departamentos sin decir cuál) y **parte cada
  decimal en dos campos** (`88950,00`), por eso se lee el XLSX; **el semestre `999` es «sin dato» y se suma al año**
  (en 2007 convive con 1 y 2); el código de departamento es la posición alfabética (verificada contra el cuadro del
  MGAP); **Montevideo no tiene arrendamientos**; faltan 77 combinaciones de compraventas que no son ceros; el id del
  recurso cambia al republicar y se resuelve por el nombre del archivo.
- **`ine_ims`: el Índice Medio de Salarios del INE, 706 meses desde enero de 1968.** Lee el `.xls` del sitio del
  INE (base julio 2008 = 100). Trampas medidas el 09/12/2026 y declaradas: **las fechas llegan como seriales de
  Excel** (`24838.0` es 1968-01-01); la base es la misma para toda la serie (1968 vale 0,00016); los últimos meses
  vienen redondeados (la variación se compara con tolerancia); un mes que falta, repetido, no positivo o con
  variación que no coincide rechaza la lectura. Es nominal: no descuenta la inflación. El cociente de 12 meses a
  octubre de 2026 (1,0594) coincide con el «Acum. 12 meses» que publica la hoja (5,94%).
- **`inia_grilla`: el balance hídrico de INIA-GRAS (IBH, ANR y PAD) por celda de 30 km, desde 2000.** Lee los CSV de
  los datasets `inia-ibh-por-grilla`, `inia-anr-por-grilla` e `inia-pad-por-grilla` (179 celdas, décadas y promedio
  mensual). Son salidas de un modelo para una pastura en crecimiento, no mediciones, y la fuente no declara umbrales
  de sequía: no se clasifica nada. Medido sobre los 81 archivos: **el recurso «ANR por grilla - 2022» baja
  `inia_gras_pad2022.csv`** (media 70 contra 12 a 22 mm de otros años), por eso `descargar` busca el archivo por nombre
  y lo rechaza; **`inia_gras_ibh2003.csv` viene con la cabecera y cero filas**; el formato cambia entre años (sin
  `id` hasta 2020, coordenadas truncadas, con ocho y con catorce decimales), y la celda se identifica por sus
  coordenadas redondeadas; las columnas `AAAA_MMD` no están en orden y el promedio del mes pondera por días; el año en
  curso viene parcial; los valores fuera de rango (IBH y PAD de 0 a 100) rechazan el archivo.
- **`inale_leche`: la remisión de leche a plantas de INALE, 298 meses desde 2002.** Lee la hoja `Listado Datos` del
  `.xls` del INALE. Trampas medidas el 09/12/2026 y declaradas: **la URL cambia cada mes** (lleva el año y el mes de
  subida) y se resuelve desde la página; las fechas son seriales de Excel; de las 5 hojas solo una es la tabla;
  **los sólidos son una cuenta** (litros × 1,03 × (grasa + proteína), desvío menor a 0,001%) y se rechaza una fila que
  no cierra; la fuente declara que 2015, 2016 y 2018 a 2023 son estimados pero no marca qué meses; abril y mayo de
  2002 repiten el mismo valor; grasa y proteína son fracciones aunque el encabezado diga `(%)`.
- **`inac_hacienda`: los precios de la hacienda gorda de INAC, 337 meses desde noviembre de 1998.** Lee la hoja
  `HACIENDA` de la serie mensual (USD corrientes por kilo). Trampas medidas el 09/12/2026 y declaradas: **la columna
  `Fecha` no coincide con `Año` y `Mes` en 37 de 88 filas** (se ignora); el mes viene como `Set` y como `set`; la
  cabecera es de dos filas con celdas combinadas y se verifica el texto exacto de las 13 columnas; las series empiezan
  en años distintos (4ta balanza en 2003, novillo de campo en 2017, ovejas en 2017) y antes son `None`; «en pie» y
  «en 4ta balanza» no son comparables (el segundo vale 1,77 a 1,94 veces el primero) y la planilla no define el
  término. **Faena: no hay fuente tabular.** INAC la publica en un boletín semanal en PDF y el catálogo no tiene un
  dataset; no se lee.
- **`ine_icc`: el Índice de Costo de la Construcción de Vivienda del INE, tres series desde 1976.** Lee el XLSX del
  INE (base junio 2023 = 100). Trampas medidas el 09/12/2026 y declaradas: **la serie de 610 meses desde 1976 es la de
  «participación pública» (`iccv_pu`), no el índice general**, que nace en junio de 2023 junto con el privado; hay
  **una versión oficial y otra recalculada**: el 09/09/2026 el INE publicó una estimación teórica de abril a julio con
  el laudo del Grupo 9 (abril: 117,71 contra 114,43 oficial) y este lector lee la oficial; junio, julio, agosto y
  octubre de 2017 son datos corregidos y salen en `corregidos`; la URL lleva la base. Un mes que falta, una cabecera
  corrida o una variación que no coincide rechaza la lectura.
- **Revisión previa a la publicación.** Los doce lectores nuevos exponen `sello(ruta, ...)`, el sello de
  procedencia (fuente, URL, fecha de la copia, sha256 y filas) que pide la regla 3 de `CONTRIBUTING.md`.
  `bps_valores` lee las filas de la tabla de forma estructural y rechaza la respuesta si alguna no se puede leer (antes
  la omitía), y deja afuera el indicador 31 (Unidad Indexada), que publica vigencias diarias que no sabe leer.
  `dgi_vencimientos` devuelve el `contexto` de cada tabla (el ordinal 18 tiene dos cuadros con fechas distintas, el
  segundo de las instituciones de asistencia médica) e imprime los plazos escritos en párrafos. `diea_tierra` acepta el
  semestre como número entero; `dinagua` trata `NaN` e `Infinity` como ilegibles y rechaza horas con segundos (se
  fusionan por minuto); `inac_hacienda`, `inale_leche` e `ine_icc` rechazan una fila con datos pero con año o fecha
  inválidos en lugar de perderla, y una planilla angosta; `inia_grilla` rechaza coordenadas no finitas;
  `inumet_avisos` valida la fecha de vencimiento entera. El manifiesto acepta un archivo por dataset (`recurso` puede
  ser un diccionario) y `fuentes estado` ya no confunde los archivos de DIEA e INIA entre sí. El control semanal de
  fuentes instala `openpyxl` y `xlrd`.
  Segunda pasada: los tres índices del INE y `inale_leche` rechazan celdas infinitas o `NaN`, fechas seriales que no son una
  fecha (sin un `OverflowError`) y variaciones que no son un número; **el IMS trae la variación de febrero de 2000 como
  texto con coma (`'-0,02'`)**, que antes se salteaba en silencio y ahora se lee y se verifica contra el índice;
  `inac_hacienda` rechaza un año infinito; `inia_grilla` rechaza un `id` que no es un número; `bps_valores` convierte un
  `zlib.error` en `BpsInvalido`; `dinagua` rechaza un nombre de estación que no es un texto; `dgi_vencimientos`
  imprime el título de cada tabla; `impo_valores` muestra los dos CRA de 1974; `diea_tierra.sello` acepta la URL con que
  se bajó la copia. No se monitorea la deriva de los archivos anuales posteriores a 2025 de `inia_grilla`: el manifiesto
  compara el del último año cerrado.
- **`fuentes` y `verificar`**: las doce fuentes entran al manifiesto; `dinagua`, `ine_icc`, `inale_leche`, `inac_hacienda`, `inia_grilla`, `ine_ims`, `bps_valores`, `dgi_vencimientos`, `diea_tierra`, `impo_valores` e `ine_ipc` tienen
  adaptador y `inumet_avisos` queda en `PENDIENTES` (una lista vacía es legítima y el CI no puede ponerse rojo por buen
  tiempo).
  **Compatibilidad:** módulos nuevos; nada de lo existente cambia.

## 0.21.4 - 2026-12-09

- **`compras`: cada adjudicación trae `fecha_adjudicacion`, la de `awards[].date`.** `fecha` sigue
  siendo la del registro publicado, que es la que ordena los archivos por mes. No son lo mismo y no
  siempre coinciden: medido el 09/12/2026, cinco ambulancias del Comando General del Ejército se
  adjudicaron el 21/01/2025 y su registro se publicó el 27/02/2025; convertir el importe con una
  fecha u otra cambia 3,1 %. El campo es `None` cuando el archivo no la trae o cuando no se puede
  leer: el OCDS no la obliga y no es motivo para rechazar el archivo.
  **Compatibilidad:** campo nuevo; `fecha` no cambia.

## 0.21.3 — 2026-12-07

- **`red.bajar`:** una descarga más corta que su `Content-Length` se reintenta y no se publica.
- **`compras`:** el error de ZIP inválido muestra el tamaño y los primeros bytes.

## 0.21.2 — 2026-12-05

- **INA:** el rango inclusivo se valida por día en horario uruguayo (UTC−03:00).
  Una observación nocturna del último día ya no se rechaza por tener fecha UTC del día
  siguiente. Se conserva el instante original en UTC y el día local en el resultado.

## 0.21.1 — 2026-12-05

- **`rut`: cuatro entradas que validaban o se informaban mal.** Un float no entero (`0.5`) ya no
  inventa dígitos (`no_entero`); `nan`/`inf` dan `no_numerico` en vez de una excepción; `'00'`,
  `'0.0'` y `'0,0'` dan `vacio_o_cero` en vez de un RUT de doce ceros que validaba; un negativo da
  `negativo` en vez de validar como su valor absoluto; `'TRUE'` da `no_numerico` y no
  `notacion_cientifica`. Salieron de la campaña de propiedades de `exp/uydatafuzz`.
  **Compatibilidad:** `validar_ci` y `validar_rut` rechazan el signo inicial con estado `negativo`;
  los guiones internos de presentación siguen admitidos. Los consumidores que enumeran los estados
  deben contemplar también `no_entero`.
- **`bcu.leer_crudo`: una fecha o una cotización ilegibles son `BcuInvalido`.** Una `Fecha` ilegible o un `TCC`/`TCV` no
  numérico levantaban `ValueError`, que la caché del MCP no captura para borrar el archivo malo.
  Una cotización infinita, `nan`, cero o negativa se rechaza (antes `inf` y `0` pasaban).

## 0.21.0 — 2026-11-28

- **`compras.precios_de_referencia()`: precios unitarios adjudicados de un producto**, el antecedente
  que pidieron los compradores en la consulta pública de ARCE (2023). Agrupa por (catálogo, unidad,
  moneda) y nunca compara una caja con una unidad; excluye con motivo los ítems con precio 0, sin
  moneda o sin unidad; por grupo da n, organismos, mínimo, cuartiles, máximo y fechas, y señala con
  su `ocid` (sin borrarlos) los precios a más de diez veces de la mediana. Medido sobre 2025:
  «guantes de látex descartable no estéril» por UNIDAD tiene mediana $1,13 (72 ítems, 12 organismos)
  y por CAJA $113 con 22 atípicos de 63, entre ellos una «caja» a $0,14. Siete tests sin red.
- Cada ítem trae su `unidad` (el `unit.name` de OCDS).
- `resumen()` da `sin_modalidad` por comprador. Medido sobre 2025: Intendencia de Montevideo 12.187
  de 16.752 (73 %), de Florida 315 de 343 (92 %), de Salto 27 de 42. Las intendencias de Durazno,
  Lavalleja, Maldonado, Rocha y Soriano no figuran como compradoras en el archivo de 2025: el dato
  abierto no prueba que no hayan comprado.

## 0.20.1 — 2026-11-28

- **Compras: la modalidad sin parsear dos veces el año.** 0.20.0 leía todos los JSON para juntar los
  llamados y después volvía a leer las adjudicaciones: el año 2025 pasó de 12,7 s a 29 s en
  `mcp-uruguay`. Ahora los llamados salen de los archivos `l-`, y los que vienen dentro de un `a-` se
  suman al recorrerlo. Mismo resultado sobre 2024 y 2025: ninguno de esos llamados tiene una
  adjudicación en el año.

## 0.20.0 — 2026-11-27

- **Compras: la modalidad de cada adjudicación** («Compra Directa», «Compra por Excepción»,
  «Licitación Abreviada»…), tomada del llamado con el mismo `ocid` en el mismo ZIP; si el llamado se
  actualizó, vale la versión más nueva. `resumen()` agrega `por_modalidad`, `sin_modalidad` y el
  filtro `modalidad` (sin tildes ni mayúsculas). Medido el 2026-11-27: **el 65,8 % de las
  adjudicaciones activas de 2025 no tiene llamado en el archivo** (68,7 % en 2024). Esas quedan con
  `modalidad=None`, nunca como compra directa, y se cuentan aparte aunque se filtre. Cinco tests sin
  red, en rojo antes del cambio.
- Motivo: la discusión pública sobre compras (en X, en la prensa, en las Juntas Departamentales) gira
  sobre «compra directa a dedo», y un porcentaje calculado con el dato abierto omite dos tercios.

## 0.19.3 — 2026-11-27

- **Sanciones: el archivo 2017–2025 se lee, con sus trampas declaradas** (issue #13). Defensa del
  Consumidor reemplazó el CSV (1.835 resoluciones, ahora con 2025) y `sanciones.leer` lo rechazaba
  por el encabezado. Medido el 2026-11-27:
  - La columna del motivo pasó a llamarse `tipo_infraccion`: se aceptan los dos nombres y la salida
    sigue siendo `motivo`.
  - **1.738 de 1.835 RUT vienen en notación científica** (`2,17795E+11`): Excel perdió dígitos.
    `rut` es `None` (nunca un número reconstruido), `rut_crudo` conserva el texto y `resumen()` los
    cuenta en `rut_cientifico`. Solo 97 filas traen un RUT utilizable para cruzar.
  - Los 229 apercibimientos de 2025 traen el monto vacío: `monto_ur` es `None`, no 0
    (`monto_sin_dato`). Antes de 2025 los apercibimientos venían con 0, que sigue siendo 0.
  - Las 307 resoluciones de 2025 no traen departamento.
  - La línea de base (`docs/fuentes.json`) pasa a este archivo, y el test `red` mide los números
    nuevos. Cinco tests sin red, en rojo antes del cambio.

## 0.19.2 — 2026-11-27

- **INUMET: el viento vuelve a bajar.** Desde el 27/11/2026 el dataset del viento publica dos
  `inumet_intensidad_de_viento.csv` con id distinto: uno congelado el 31/10 y otro al día.
  `inumet.descargar` rechazaba («2 recursos de datos, se esperaba 1»). Ahora, entre recursos con el
  **mismo nombre de archivo**, toma el de `modificado` más reciente; con nombres distintos o con la
  fecha más reciente repetida sigue rechazando. Probado contra el catálogo real: 198.003 filas, última
  observación del día. Tres tests sin red, en rojo antes del arreglo.

## 0.19.1 — 2026-11-27

- **El Parlamento vuelve a responder: cambia la forma del `User-Agent`.** parlamento.gub.uy, detrás
  de CloudFront, respondía 403 desde fines de octubre a `uydatos/0.19.0 (lectura de datos abiertos)`
  y también a curl, a `python-requests` y a Googlebot. Con `Mozilla/5.0 (compatible; uydatos/X;
  +https://github.com/manusabbath-arch/uy-datos-abiertos)` responde 200 y entrega el CSV de leyes
  completo (≈1 MB, 64 s de descarga, medido el 2026-11-27). Es la convención con que se identifica un
  cliente que no es un navegador: el nombre, la versión y el repositorio siguen a la vista. Test de la
  forma en `test_version.py`.

## 0.19.0 — 2026-11-27

- **`uydatos.feriados`: feriados nacionales y días hábiles, sin red.** La lista sale del Decreto-Ley
  14.977, los cinco pagos de la Ley 12.590 (art. 18) y los traslados de la Ley 16.805 en la redacción
  de la Ley 17.414: solo el 19/4, el 18/5 y el 12/10 se corren al lunes. Carnaval y Turismo se
  calculan desde la Pascua. `feriados_de` devuelve una lista porque dos feriados pueden caer el mismo
  día (19/04/2025, dentro de Turismo). `dias_habiles` devuelve las dos definiciones de hábil: sin
  ningún feriado y sin feriados pagos. Años anteriores a 2002 se rechazan, porque regía otra redacción
  de la ley. Los esperados de 2026 y 2027 salen de un calendario publicado, no del módulo.
- **`compras.iterar_adjudicaciones`: una adjudicación por vez.** `leer_adjudicaciones` arma la
  lista del año entero. Medido el 2026-11-27 con el ZIP de 2025 (140.144 adjudicaciones): pico de
  473 MB asignados con `leer_adjudicaciones` y de 176 MB recorriéndolo con el iterador, que tiene
  un JSON mensual en memoria por vez. `leer_adjudicaciones` queda igual (es `list()` del iterador).
  Los rechazos se levantan al iterar: uno de un mes tardío llega después de los meses anteriores.

## 0.18.0 — 2026-11-21

- **Descargas concurrentes: cada una a su propio parcial.** `red.bajar` ya publicaba con
  `os.replace`, pero el temporal se llamaba `.<archivo>.parcial`: dos bajadas del mismo destino a la
  vez escribían el mismo archivo y una publicaba la copia mezclada de las dos, o fallaba con
  `FileNotFoundError` porque la otra se lo había llevado. Ahora el nombre lleva un sufijo propio.
  Test de dos hilos con una barrera entre tandas: en rojo contra 0.17.3.
- **`uydatos.calidad`: marcas de calidad de una serie de sensores.** `marcar()` devuelve una marca
  por lectura (`ok`, `rango`, `plano`, `salto`, `sin_dato`) con las cuatro pruebas de QARTOD: fuera
  de los límites de la fuente, el mismo valor `repeticiones` veces seguidas (sensor trabado), un
  cambio mayor que `max_salto`, o el dato que falta. No corrige ni interpola: marca, y quien
  responde decide qué hacer. Los límites son explícitos por fuente —no hay un rango universal— y
  `sugerir_limites()` da un punto de partida medido sobre la propia serie, para revisar a mano.
  `resumen()` cuenta cada marca con las cinco claves siempre presentes: un cero es información.

## 0.17.3 — 2026-11-21

- **Lector nuevo `uydatos.censo`: la población oficial del Censo 2023.** Lee los tabulados XLSX del
  INE: el cuadro 12 (19 departamentos, con área) y el 13 (660 localidades con código de 5 dígitos).
  Son datos ponderados y difieren de la capa cartográfica que lee `uydatos.limites` (Salto 112.527
  contra 114.043; Paysandú ciudad 79.457 contra 81.489), y reflejan la corrección del INE de mayo
  de 2026 (Paysandú departamento 121.838; el comunicado de resultados finales decía 121.843). La fila
  `Total` del cuadro 13 se compara con la suma de las localidades y el archivo se rechaza si no
  cierra. Motivo: la eval de mcp-uruguay falló tres corridas seguidas en las dos preguntas de
  población porque la única cifra disponible era la de la capa.

- **`uydatos.red.bajar` va en streaming: 27 MB de archivo ya no son 27 MB de pico.** El cuerpo se
  escribe en trozos a un temporal en la misma carpeta y se publica con `os.replace` solo si la
  bajada sale entera: nunca queda un `destino` parcial, el temporal se limpia si los reintentos
  se agotan, y una respuesta vacia no se escribe como antes. Medido con el archivo de compras de
  27 MB (tracemalloc): el pico de `bajar` bajo de 27.1 MiB a 134 KB (207x); el de `pedir` sigue
  en 27.1 MiB porque su contrato devuelve el cuerpo entero. La fake de tests aprendio el contrato
  real de `HTTPResponse.read(n)`: consume, da trozos hasta el vacio.

## 0.17.2 — 2026-11-21

- **El sdist ya no viaja con `tests/`.** Cierre de la clase que motivó la purga: mientras los
  tests iban dentro del sdist, cualquier fixture real se publicaba aunque el HEAD estuviera
  limpio (`docs/2026-11-17-purga-datos-de-terceros.md`). La guarda de privacidad sigue corriendo
  sobre el árbol versionado; la excepción que la declaraba «saltada en un sdist» ya no hace
  falta porque el sdist directamente no la lleva.

## 0.17.1 — 2026-11-21

- **La fixture de sanciones perdió el nombre real de una empresa sancionada.** `9228b9e` cambió el
  RUT de esa fila y dejó el nombre: la fila era un registro real del archivo del DSS (medido el
  2026-11-17 contra el dataset público: mismo nombre, fecha, departamento, infracción y sanción).
  Ahora la razón social y el nombre comercial son ficticios. El RUT real sigue en los sdists
  publicados de 0.3.0 a 0.12.1 y el nombre en los de 0.14.0 a 0.17.0 (los wheels no traen tests);
  eso lo resuelve una publicación, no un commit.
- **La guarda de privacidad también mira cédulas.** `rut.es_ci_valida` ya validaba el dígito
  verificador; faltaba aplicarlo sobre lo versionado. Tres guardas de ruido medidas el 2026-11-17:
  una fecha `YYYYMMDD` pasa el DV por casualidad (una de cada diez), una corrida de 8 dígitos
  dentro de un hash hexadecimal también, y `1.234.567-2` es el ejemplo publicado. Sin las tres, la
  guarda marcaba 8 falsos positivos sobre 54 candidatos.
- **El término de la lista privada tiene su caso plantado.** La forma genérica ya se probaba; ahora
  `_hallazgos_en` se prueba con un término inventado, así el mecanismo no queda verde por vacío.

- **`uydatos.red.pedir`: una lectura truncada se reintenta.** `http.client.IncompleteRead`
  no hereda de `OSError`, así que una descarga cortada salía del bucle de reintentos sin
  reintentar: el 2026-11-16 el archivo de compras de 27 MB llegó cortado y el cron de
  `mcp-uruguay` se cayó (`mcp-uruguay` ya lo atrapaba en su propia capa; la biblioteca no).
  Ahora se atrapa `http.client.HTTPException` igual que un error de red y el mensaje final
  nombra la causa.
  - Deuda medida, fuera de este cambio: el cuerpo se lee entero en memoria. 27 MB de
    archivo dan 27 MB de pico (`tracemalloc`, `pedir` y `bajar`); streaming lo bajaría a un
    chunk.

## 0.17.0 — 2026-10-27

- **`uydatos.ina`: nivel y caudal del río Uruguay**, del sistema de alerta del INFORM de la
  INA (`alerta.ina.gob.ar`, abierta y sin token). El mismo dato que publica el HTML de
  Prefectura, con fecha de carga (`timeupdate`): en las escalas de Prefectura de Salto Grande
  Arriba/Abajo y Concordia, con la serie histórica completa desde 1931 en un solo request
  (37.876 lecturas de altura y 33.118 de caudal, con orden y rangos medidos).
- **Las trampas que hacen que el archivo valga la pena**, todas medidas el 2026-10-27 en
  `docs/2026-10-27-ina-a5-medicion.md`:
  - El id es de **serie, no de estación**, y por nombre se lee la fuente equivocada: la
    estación 283 «CONCORDIA (DNCPVN-61…)» es de Brasil (`rio: RIO URUGUAI`).
  - El API **no valida el rango**: `timestart > timeend` responde **HTTP 200 con cuerpo
    vacío**, y también una serie `has_obs: false` (la 938, "Aporte Salto Grande").
  - **No declara la unidad** (`unit_id` vacía en las 37.876 filas y la metadata sin unidad):
    la fija el lector, `H` = m y `Q` = m³/s.
  - La cadencia **no es un dato por día** (2.524 de 34.932 días traen 2 lecturas) y 52 filas
    están a las 00-02Z: su día uruguayo es el anterior; el desfase va como parámetro.
  - **El dato del día se carga por la tarde** (12:43-18:01 UY): la frescura se decide contra
    `timeupdate`, no contra el reloj de la bajada.
  - **El caudal de Concordia (928) trae 3,5 meses de atraso**, y la cadena de cache sirve
    versiones viejas a la primera consulta del día (medido con la misma ventana dos veces).

## 0.16.0 — 2026-10-25

- **`uydatos.ose`: calidad del agua potable de OSE**, de su propio CKAN (`datos.ose.com.uy`, 28
  datasets que no están en catalogodatos.gub.uy). 36 trimestres completos de 2017-T1 a 2025-T4:
  152.967 análisis de bacteriología y 531.679 de fisicoquímico, en 38 y 41 localidades.
- **Las trampas que hacen que el archivo valga la pena**, todas medidas el 2026-10-25:
  - El separador decimal **se parte por localidad**, no por año: de los 35.070 valores de pH con
    punto, 35.062 son de Montevideo. Un lector con un solo separador pierde el 26% de las lecturas
    de pH del país sin dar error.
  - El 93,7% de los valores de color verdadero (124.424 de 132.745) son límites de detección
    (`<5`, `<2,5`): `valor` y `condicion` van en campos separados y nunca se mezclan.
  - **Cuatro filas en 531.679 traen el signo al revés** (`>0,2`, `>5`): el mismo número que el
    límite de detección de su columna, casi seguro un error de carga. Se devuelven como
    `mayor_que`; el lector no los da vuelta. Esta trampa no se midió a mano: la encontró el propio
    lector al rechazar la fila 55.440.
  - El pH llega a **251,0** en una escala de 0 a 14, y es **una sola fila** (2017-T2, Melo); el
    siguiente valor más alto es 10,5. Por eso la columna queda **sin rango** y los extremos se
    declaran en `resumen()`: un rango 0-14 habría rechazado 531.679 filas por una.
  - La bacteriología es categórica (`Ausencia` 151.980, `Presencia` 985) y aun así trae `<1` **dos
    veces**, las dos en Laguna del Cisne y las dos en 2020.
  - 1.773 y 3.161 muestras aparecen con **más de un laboratorio**: contar filas sobrecuenta
    muestras (76.784 y 133.598 reales).
  - El nombre del recurso lleva el rango de fechas adentro y cambia cada año: se elige por el
    nombre del archivo y **por prefijo**, porque el de metadatos contiene los dos nombres.
- **`catalogo.accion()`, `catalogo.recursos()` y `catalogo.datastore_search()` aceptan `base`**: el
  catálogo nacional dejó de ser el único CKAN del paquete. `datastore_search()` además acepta
  `filtros`, con la trampa documentada: los campos vienen tipados `text` y filtrar `{"ANIO": 2025}`
  con un entero devuelve **HTTP 409**.
- `ose` queda en `verificar.PENDIENTES` a propósito: bajar 122 MB cada semana contra un dataset que
  se actualiza una vez al año es desperdicio que paga la fuente, y la señal de cambio sale gratis de
  `ose.recursos_vigentes()` y `ose.hace_falta_bajar()`.

## 0.15.1 — 2026-10-19

- **`revisiones.desde_json` no cuenta como sanas a las fuentes que no se midieron.** El primer
  resumen del CI decía «sanas 19» con 8 fuentes que piden un parámetro: un verde inflado es peor que
  un amarillo. Ahora sanas son las que se midieron y no cambiaron (11 de 21).
- **El informe del CI corre aunque los tests de red fallen** (`if: always()`): la primera corrida los
  vio salteados justo cuando más servían —el Parlamento contestaba `403` desde el runner y el informe
  es lo que dice qué pasó—.
- `docs/2026-10-19-informe-de-fuentes.md` §7: lo que encontró la primera corrida (Parlamento con
  `403` desde el runner, INDEC de 117 a 65 filas, URSEA que cambia de bytes a diario), y por qué la
  línea de base no se tocó.

## 0.15.0 — 2026-10-19

- **El informe de las fuentes se compara contra una línea de base versionada.** `docs/fuentes.json`
  es el informe aceptado de las 21 fuentes (13 medidas, 8 con su motivo); `--baseline` compara la
  corrida de hoy contra ese archivo, `revisiones.markdown()` lo escribe como tabla y
  `--falla-si-cambio` sale 1 cuando una fuente se rompió o cambió de columnas. El CI semanal sube el
  informe como artifact de 90 días y escribe el diff en el resumen: antes la tabla del lunes se
  miraba y se olvidaba, porque no tenía contra qué compararse.
- **`--esquema`**: el diccionario observado (columnas por fuente, con la fecha del informe) se lee
  sin red desde el mismo JSON. No declara tipos: `hojas` es el único lector que los conoce.
- **`--json` pasa a llamarse `--salida`** (sigue andando como alias). El sha256 se informa pero no se
  usa como fallo: medido hoy que `ursea` da 49.106.270 bytes y otro sha en dos corridas de cuatro
  minutos aparte, y `limites` hace lo mismo con el WFS.
- **Los motivos de las 8 pendientes se leen como frases**: decían «requiere no lee una fuente…»,
  porque el prefijo «requiere» se pegaba a un texto que ya era una oración.
- Lo que el informe **no** mide, escrito para no prometerlo (`docs/2026-10-19-informe-de-fuentes.md`):
  distribución (nulos, rangos por columna) y linaje. Sí mide volumen, esquema y la fecha que declara
  el catálogo.

## 0.14.0 — 2026-10-19

- **Nuevo: `uydatos.verificar`**, el contrato de forma de las fuentes. Baja cada fuente, la lee
  entera con su propio lector y reporta filas, columnas, bytes y sha256; `--json` deja un informe
  comparable semana a semana. Trece fuentes se verifican sin parámetros (ANCAP, ventas, BCU, compras,
  elecciones, IBGE, INDEC, INIA, INUMET, límites, Parlamento, sanciones, URSEA) y ocho declaran qué
  parámetro les falta, con el motivo escrito: `ideuy` una dirección, `mides` un indicador,
  `observatorio` un slug, `salto_grande` una estación, `hojas` un archivo, `catalogo`/`rut`/`semanas`
  no leen una fuente. Un lector nuevo sin adaptador ni motivo se cae en el test, igual que en el
  manifiesto. Medido el 19/10: la corrida completa de las trece tarda más de siete minutos (INIA
  son 57 CSV y compras un ZIP), así que es un trabajo del lunes, no de cada commit.
- **Nuevo: `uydatos.revisiones.revisadas`**, la pregunta que faltaba: **qué filas que ya estaban
  cambiaron de valor**. Un archivo que crece se nota; uno que se reprocesa reescribe el pasado y el
  total no cambia. `desde_json` compara dos informes de `verificar` y dice qué fuente se rompió, cuál
  cambió de columnas y cuál cambió de tamaño (con umbral: `max(10 filas, 20%)`), y
  `python -m uydatos.revisiones desde-json datos/` compara los dos últimos informes de un directorio.
- **Nuevo: `uydatos.errores.DatosInvalidos`**, la base de los diecinueve rechazos del paquete: un
  consumidor atrapa el de cualquier fuente con un solo `except`, en vez de importar diecinueve
  clases. Sigue siendo `ValueError`, así que el código escrito contra la 0.13.0 no cambia.
- **Corregido: un RUT real estaba versionado.** El barrido de `git ls-files` con el validador del
  propio paquete encontró seis RUT con dígito verificador válido en archivos versionados; uno era el
  de una empresa sancionada, copiado del archivo del DSS a un doc y a una fixture. Se reemplazó por
  uno sintético y `tests/test_privacidad.py` ahora falla si vuelve a entrar uno, con una lista corta
  y explícita de los inventados —y sin publicar el número en el mensaje, que la guarda tampoco puede
  publicar lo que protege.
- `docs/2026-10-18-opp-medicion.md`: la OPP son 19 datasets y 18 tienen su último recurso de 2021 o
  antes (2012, 2016, 2017 y quince de 2021); queda escrita la decisión de no escribir el lector.
  Medido también que tres fichas declaran `metadata_modified` de 2022 con recursos de 2021.
- Link rot: medido, no es un problema de este catálogo (44 de 45 recursos responden `200` en dos
  muestras); no se agregó el censo.

## 0.13.0 — 2026-10-17

- **Nuevo: `uydatos.sanciones`**, las sanciones aplicadas a empresas por Defensa del Consumidor:
  1.528 resoluciones de 2017 a 2024, con RUT, razón social, motivo, fecha y monto. Trampas medidas: el
  recurso se llama «Sanciones aplicadas a empresas» y **no** como el archivo, así que el lector toma el
  único CSV del dataset; el `rut` viene **con relleno a la derecha** (1.443 de 1.528) y una fila tiene
  un RUT de 3 caracteres, que se cuenta en vez de arreglarse; la fecha es `d/m/AAAA` de ancho variable;
  `monto_ur` es entero y **0 es un cero medido**, no un nulo; y la única resolución de Salto no existe
  (todas son de Montevideo). El archivo tiene el **mismo sha256 que el 09/10** aunque el catálogo
  declare `metadata_modified` 2026-03-22: una fecha del catálogo no es una revisión.
- **Datos personales**: el lector devuelve `razon_social` y `rut` de personas jurídicas y, en algunos
  casos, de personas físicas. El archivo es público, pero el repositorio no publica esos datos y el
  README declara el límite.
- **Nuevo: `uydatos.fuentes`**, el manifiesto de las fuentes —una fila por lector, 21— y `deriva()`,
  que pregunta al catálogo **si el recurso se modificó después de la última medición**. No guarda
  URLs: pregunta cuál es el recurso vigente, que es la lección de la 0.12.1. Los ids de dataset se
  importan de la constante que cada módulo ya declara, así que no se escriben dos veces; `movido`
  significa «volver a medir», no «el dato cambió». `python -m uydatos.fuentes estado` es el comando
  del lunes, y el CI lo pega en el resumen del trabajo. `CADENCIA` marca las fuentes que se
  republican solas (INUMET, diaria): el aviso las distingue, porque uno que grita todas las semanas
  se ignora —y con él, las que sí importan.
- **Nuevo: `uydatos.revisiones`**, `comparar()` entre dos copias de la misma fuente: claves nuevas,
  borradas y cambiadas, filas sin clave, y un rechazo cuando el encabezado cambió («un cambio de
  columnas es otra fuente») o cuando la clave se repite. Sin dependencias y sin red.
- **`uydatos.catalogo` suma el mapa del catálogo**: `nombres()`, `todos()`, `faltantes()` y
  `formatos()`, con `--faltantes` y `--formatos` en la línea de comandos. Medido el 17/10: el endpoint
  de la lista trae **2.777** datasets y el buscador **2.716**, y los 61 que faltan son fichas
  `state=active` con **cero recursos** (visualizadores, apps, webservices), no datasets borrados. El
  facet de formatos cuenta datasets, no recursos: **2.553 de 2.716 (94%) declaran al menos un CSV**, y
  `res_format` tiene nueve formas de decir CSV.
- **Nuevo: `tests/test_trampas.py`**, las trampas declaradas reproducidas sobre archivos armados con
  `tmp_path` (dos BOM en ANCAP, la fila de error de INUMET, la estación fantasma, la respuesta mala del
  BCU, el XLSX con extensión `.xls`), más la mitad que faltaba: **el archivo válido tiene que pasar**.
  Un lector que rechaza todo pasa cualquier guarda de rechazo.
- CI: 3.14 en la matriz (esta máquina corre 3.14.7) y el estado de las fuentes en el resumen del
  trabajo del lunes.
- Docs nuevos: `docs/2026-10-17-oportunidades.md` (qué se toma de DBnomics, la API de series de
  Argentina, Frictionless, el análisis de mutación del *Fuzzing Book* y el estudio de link rot, y qué
  datos de Uruguay quedan por leer) y `docs/2026-10-17-mapa-del-catalogo.md`.
- **Docstring de `compras`**: los estados de 2025 son 3 `cancelled`, 5 `unsuccessful` y 8 `pending` (medido sobre el
  archivo de 2025), no 360 y 110. Sin cambio de comportamiento. El test de red de INUMET afirma un piso (el dataset crece
  todos los días) en vez de un conteo exacto.

## 0.12.1 — 2026-10-14

- **Arreglo: `ancap.descargar()` y `ancap_ventas.descargar()` ya no fallan con 404 cuando ANCAP
  republica.** El 12/10/26 ANCAP republicó sus dos datasets y el id de cada recurso cambió
  (`1a37fc4a` a `c486544e` en precios, `019414ce` a `e3699b01` en ventas): la URL fija dio 404 y la
  corrida semanal de `mcp-uruguay` falló. Ahora las dos preguntan al catálogo cuál es el CSV vigente
  (`url_vigente()`, por el nombre del archivo; cero o dos CSV se rechaza) y caen a `URL_CSV`, ya
  actualizada, solo si el catálogo no responde. Con una `url` explícita no consultan nada.
  **Quien tenga instalada la 0.12.0 sigue con la URL vieja hasta que actualice.**

## 0.12.0 — 2026-10-11

- **`uydatos.parlamento` suma los pedidos de informes de Diputados y la nómina**: `leer_pedidos`,
  `leer_nomina`, `identificar` y `resumen_pedidos`. Los pedidos (artículo 118 de la Constitución)
  vienen uno por uno, con organismo, autores, tema, estado y los enlaces al oficio y la respuesta:
  2.532 en la legislatura 50. Trampas medidas: la metadata dice dos estados y hay cuatro; «SIN
  CONTESTAR» incluye 115 pedidos con más de 45 días que no figuran como vencidos; no hay fecha de
  respuesta; los coautores van separados por `+` y la metadata lo deja trunco; 242 contestados sin
  enlace a la respuesta; y **la tasa de respuesta cae con la antigüedad** (92,5% de los pedidos del
  primer semestre de 2025, 31,9% de los del segundo de 2026), así que la comparación entre
  organismos se hace por cohorte (`presentados_hasta`) y sobre los pedidos con el plazo cumplido.
  La nómina identifica a 131 de 133 autores sin ambigüedad; **la edad no se lee**.
- `python -m uydatos.parlamento bajar` acepta los datasets de un solo archivo sin legislatura.

## 0.11.0 — 2026-10-11

- **Nuevo: `uydatos.ursea`**, el precio de paridad de importación (PPI) de los combustibles que
  calcula URSEA, su desglose desde el FOB en USD/m³, y el precio ex planta de ANCAP, con
  `comparar()`: **¿ANCAP vende por encima o por debajo de lo que costaría importar?** Se compara sin
  impuestos contra sin impuestos (el ex planta de ANCAP ya los descuenta) y con la mezcla de
  agrocombustibles; el PPI de la ventana que cierra el 25 rige el mes siguiente. Trampas medidas: el
  recurso «PPI al consumidor final 2002-2020» es idéntico byte a byte al de componentes (la serie
  histórica se perdió del catálogo); tres modelos de PPI que no se empalman; una ventana que termina
  antes de empezar (se descarta, no se corrige); la vigencia publicada repite el mes en 2 de 355
  filas; `FuelP_ExP` es con impuestos aunque su nombre diga lo contrario; el GLP viene en $/l en un
  archivo y en $/kg en el otro; el ex planta de ANCAP es un registro acumulado de 19.105 filas para
  1.204 pares, con tres formatos de fecha (`202,608` incluido) y 93 pares contradictorios, todos de
  gases. Medido: de 2022 a 2026 la Súper 95 y el Gasoil 50-S quedan en promedio a −1,4% y −0,8% de
  la paridad, con abril de 2026 en −10% y −31%.

## 0.10.0 — 2026-10-11

- **Nuevo: `uydatos.observatorio`**, los indicadores sociales del MIDES leídos de su página viva en
  gub.uy, con la ficha (unidad, fuente, forma de cálculo, período). **Por qué no alcanzaba
  `uydatos.mides`: la copia del catálogo quedó congelada en 2019** —medido sobre 60 indicadores: los
  57 legibles tienen `metadata_modified` de 2019, su último dato es de 2011 a 2017, y el único que
  llega a 2025 es una proyección; 3 no tienen recursos—, mientras la página viva llega a 2024. La
  lista sale del sitemap (1.264 indicadores). Trampas medidas sobre 159 páginas: la tabla está
  siempre y el gráfico no; las páginas de formato viejo usan punto decimal y una tenía la tabla
  desordenada, así que **se rechazan**; `-` y `.` son «sin dato»; una dimensión puede no tener
  filtro y aparecer entre las opciones de años; hay celdas con basura (`@`, `HOJA127b`) que hacen
  rechazar la página; 2 tablas traen columnas sin encabezado llenas de ceros; las filas «Total» van
  mezcladas (103 de 150); los mapas por departamento muestran un solo año (se marca `parcial`); la
  ficha dice otro año de fin que la tabla en 20 de 150. Lee 150 de 159.

## 0.9.0 — 2026-10-10

- **Nuevo: `uydatos.ancap_ventas`**, la cantidad de ventas de combustibles por mercado, producto y
  mes: el **denominador de mercado** que le faltaba a `uydatos.ancap`, que trae los precios. Trampas
  medidas sobre el archivo de 1.200 filas: la columna `Unidad` **mezcla miles de m³ con toneladas**
  (1.178 y 22 filas, las de toneladas son los combustibles sólidos del mercado interno), así que
  `serie_mensual()` pide la unidad y `resumen()` las suma aparte; el archivo es una **ventana móvil de
  cinco años** y los huecos no son sólo el año en curso (2024 sin octubre, 2025 sin agosto a
  octubre); `QUEROSENO` y `QUEROSENOS` parecen el error de tipeo del otro y son de familias distintas;
  hay 6 correcciones negativas que se leen y se suman.
- `mcp-uruguay` 0.8.0 mueve su pin a `>=0.9,<0.10` y usa `ancap_ventas` en la herramienta
  `ventas_combustible`: con el pin viejo el servidor resolvía la 0.8.0, que no trae el módulo.
- **La ECH del INE no es alcanzable desde el catálogo.** Sus siete datasets declaran 25 recursos
  contra `www.ine.gub.uy`, y **los 25 devuelven HTML** —la portada del sitio nuevo, con el `uuid`
  conservado como consulta—, no un archivo (medido el 10/10/26). No es un certificado roto ni un host
  caído: es link rot, y el `formato` declarado miente. Queda la guarda
  `test_los_recursos_de_la_ech_no_bajan_un_archivo` (marcada `red`), que falla el día que alguno
  vuelva a entregar un archivo.
- El docstring de `uydatos.compras` numeraba su lista `1, 2, 3, 8, 4, 5, 6, 7`. Ahora va en orden.

## 0.8.0 — 2026-10-10

- **Nuevo: `uydatos.parlamento`**: asistencias del Senado y de Diputados por legislatura (46 a 50),
  proyectos entrados (42 a 50, desde 1985) y leyes promulgadas. Trampas medidas: todos los recursos
  terminan en la URL `csv` (la legislatura sale del título); hay 3 a 4 veces más personas que bancas,
  por los suplentes, así que `resumen_asistencias` exige un mínimo de citaciones; no hay identificador
  de persona y los homónimos no se unen; hay filas sin nombre; 311 proyectos están en dos
  legislaturas; las leyes traen 2 filas duplicadas y una «ley 0», y la fecha del catálogo no dice de
  cuándo es el dato. Se exige que citaciones = asistencias + faltas, que se cumple en las 10
  legislaturas.

## 0.7.0 — 2026-10-10

- **Nuevo: `uydatos.compras`**, las adjudicaciones del Estado (ARCE, OCDS 1.1) desde 2002: organismo,
  ítems, cantidad, precio y moneda, con totales por moneda y `convertir()` a pesos con la cotización
  del día. Trampas medidas sobre 2024 y 2025: el catálogo lo declara JSON y es un ZIP cuya estructura
  cambia entre años; el total es cantidad × precio; hay llamados y anulaciones mezclados con las
  adjudicaciones (las anulaciones no apuntan a ninguna adjudicación publicada); solo las `active`
  son gasto; hay adjudicaciones sin comprador o sin proveedor. Y la más importante: **el total del año
  está dominado por registros imposibles** —un ítem es el 77% de lo adjudicado en pesos en 2024, otro
  el 53% en 2025—, así que `resumen()` devuelve siempre los mayores ítems con su peso y su `ocid`.
- `uydatos.bcu` suma euro (1111), franco suizo (5900) y rand (1620).
- **Nuevo: `uydatos.hojas`**, para leer planillas XLSX y XLS. El motor se elige por **la firma del
  archivo** y no por el `formato` que declara el catálogo, que miente: de 24 recursos declarados
  `XLS`, **23 son en realidad XLSX** y el único `.xls` de verdad de la muestra es el de AGESIC.
  openpyxl tiene sus propias dos trampas —se fía de la extensión, y en modo `read_only` informa 1×1
  cuando la hoja no declara su dimensión— y las dos quedan sorteadas. Las dependencias son
  **opcionales** (`pip install uydatos[hojas]`), así que el paquete base sigue sin ninguna: sin el
  extra, la suite saltea el módulo en vez de fallar.
- **`docs/2026-10-10-hojas-medicion.md`**: la medición de las planillas del catálogo, con lo que sí
  se puede bajar y lo que no (los `.xls` de la ECH del INE viven en el sitio viejo del INE, con el
  certificado roto, así que leer `.xls` no la destraba por sí solo).
- **Corregido en el README**: `uydatos.mides` no estaba en la tabla de módulos.

## 0.6.0 — 2026-10-10

- **Corregido: las mesas de observados se reconocían por la serie `?ZZ`**, medida solo en 2024. En
  Montevideo 2025 la serie es `A1` o `A2`, así que esas mesas se contaban como comunes (los totales no
  cambiaban; la clasificación y el filtro sí). Ahora se reconocen por **0 habilitados y 0 emitidos**,
  verificado en las tres elecciones: 118, 114 y 199 mesas, con lo declarado y lo escrutado a menos de
  0,72%.
- **Cambia la API de `votos_por_lema`**: `incluir_observados` se reemplaza por
  `excluir=mesas_de_observados(totales)`, porque el desglose no trae habilitados ni emitidos.

## 0.5.0 — 2026-10-10

- **Nuevo: `uydatos.elecciones`**, los resultados de la Corte Electoral por mesa: totales, votos
  por partido (hoja + lema) y plan circuital, de las nacionales 2024, el balotaje 2024 y las
  departamentales 2025. Trampas medidas: los observados se escrutan en **mesas especiales** (serie
  `?ZZ`, 0 habilitados y 0 emitidos) y no tienen localidad; los nombres de columnas, partidos y
  tipos de circuito cambian entre elecciones; el departamento viene en un código propio; la columna
  del local termina en espacio. **No lee la integración de las hojas**, que trae la credencial
  cívica de cada candidato.
- **`docs/2026-10-10-datos-civicos.md`**: el análisis de los datos cívicos —elecciones, Parlamento,
  compras del Estado— con las trampas y los datos personales de cada uno.

## 0.4.0 — 2026-10-10

- **Nuevo: `uydatos.limites`**: los límites del INE —departamentos (vía la IDE) y las 652
  localidades (vía el MIDES), con población y viviendas en los campos `pob_tot_23`/`viv_tot_23`— y
  en cuál cae un punto (`ubicar`, `mas_cercana`), sin dependencias de geometría. Trampas medidas el
  10/10/2026: la capa trae **20 polígonos de departamentos**, uno es el **«LIMITE CONTESTADO»** con
  Brasil y lleva el código y el ISO de Artigas; sin `srsName=EPSG:4326` llega en metros (UTM 21S) y
  ningún punto en grados cae adentro; un error del WFS llega en XML con HTTP 200.
- **`ideuy.inversa()`**: las direcciones más cercanas a un punto, ordenadas y con su distancia.
  `reverse` devuelve la más cercana **esté donde esté** (un punto en el mar dio una calle de
  Maldonado a 190 km), no respeta `limit` y `rutakm` devuelve lat/lng 0,0 con `state: 1`: esas
  respuestas se descartan.
- **Corregido: `catalogo.buscar(formato=...)` daba 0 para `geojson`.** El filtro de CKAN distingue
  mayúsculas y el catálogo publica «GeoJSON» (21 recursos), no «GEOJSON». Ahora busca todas las
  variantes que existen (`variantes_de_formato`).

## 0.3.0 — 2026-10-10

- **Nuevo en `uydatos.salto_grande`: las lecturas** (`DatosHidrometeorologicos`) de altura, lluvia
  y caudal cada 15 minutos, con `tramos()`, `resumen_diario()` y `cobertura()`. Trampas medidas el
  10/10/2026: `-999` es sin dato, una fecha en otro formato devuelve cero lecturas sin error,
  `fechaHasta` es las 00:00 y no el día entero, más de 31 días es un SOAP Fault y hay huecos.

- **Nuevo: `uydatos.inumet`**, las observaciones meteorológicas horarias de INUMET en siete
  estaciones del país (temperatura, precipitación puntual, humedad, viento, presión y
  insolación). Rechaza la fila cuyo `estacion_id` trae el texto de un error del servidor
  (`' please try again later.'`, medido en los dos archivos completos) y no agrega un día local
  al que le falte una observación. Ver `docs/2026-10-09-fuentes-candidatas.md`.
- **La cadencia por variable está declarada y medida** (`OBS_POR_DIA`): temperatura, precipitación,
  humedad y presión son horarias, **el viento publica 12 por día** y la insolación es diaria.
  Medir el viento contra 24 horas dejaba todos sus días en `None`.
- **`resumen()` declara los extremos por columna.** El metadato de insolación dice «horas de brillo
  del Sol» y el archivo trae **4 valores por encima de 24 de 3.437** (Salto 63,2; Artigas 38,0;
  Mercedes 37,6; Colonia 33,2), tres el 01/08/2026. No se corrigen ni se descartan: `heliofania`
  no lleva rango a propósito, porque un (0, 24) rechazaría el archivo entero.
- **Nuevo: `uydatos.mides`**, el lector de familia de los **1.869 indicadores de MIDES** —el 69% del
  catálogo—. La forma es una sola: cero o más columnas de dimensión de **nombre libre**, y siempre
  `año` y `valor` al final, en ese orden (49 de 49 en una muestra de 50; 25 archivos enteros sin una
  sola fila torcida ni una celda vacía). No hace falta declarar columnas por indicador. La trampa
  es la codificación: los CSV vienen en **cp1252**, y leerlos como UTF-8 no falla, convierte `año` en
  `aÃ±o` — el lector rechaza el encabezado que no cierra en `año, valor`, que es el detector.
  Ver `docs/2026-10-09-mides-medicion.md`.
- **Nuevo: `uydatos.red`**, la única salida a la red del paquete: User-Agent propio, timeout y
  tres reintentos (un 4xx no se reintenta). Los siete lectores pasan por ahí; el BCU era el único
  que no mandaba User-Agent.
- **Nuevo: `uydatos.procedencia`**, el sello de un número: fuente, fecha de la copia, sha256, bytes y
  filas. Una ruta que no existe se rechaza.
- **`uydatos.catalogo`**: `buscar()` por texto, organización y formato, con el conteo total y los
  facets; `datastore_search()` para consultar filas sin bajar el archivo; `accion()` para el resto
  de la API de CKAN.
- **`python -m uydatos <lector>`**: los subcomandos de todos los lectores en un solo lugar.
- Guía de contribución (`CONTRIBUTING.md`), plantilla para escribir un lector nuevo y documentos de
  medición de fuentes candidatas en `docs/`.

## 0.2.1 — 2026-10-09

- Publicado en PyPI: `pip install uydatos`. Se publica solo al crear una Release en GitHub, con
  trusted publishing (sin tokens).
- Marcado como paquete tipado (`py.typed`), con clasificadores y palabras clave.
- Insignias y un resumen en inglés en el README.

## 0.2.0 — 2026-10-09

- **Nuevo: `uydatos.ideuy`**, geocodificación de direcciones uruguayas con la API pública de IDE.uy.
  Cada resultado lleva su calidad (`puerta_exacta`, `puerta_aproximada`, `esquina`,
  `calle_sin_numero`) y descarta lo que la API devuelve sin haberlo encontrado:
  - el centro de la localidad;
  - **otra calle**: una calle inexistente devolvió "CALLE N 2570" con el mismo aviso que una
    puerta ajustada;
  - las respuestas de texto libre que no son una esquina.
- Las esquinas se piden a v1 como `ESQ` (con `Y` no las reconoce) y en los dos órdenes de
  calles, porque v1 depende del orden. Si v1 no responde, se conserva el resultado de v0.
- CI: tests en Python 3.10 a 3.13 y Windows, y una corrida semanal contra las fuentes reales.

## 0.1.0 — 2026-10-09

Primera versión: BCU, ANCAP, INIA, Salto Grande, INDEC, IBGE, RUT y cédula, semanas ISO y el
catálogo de datos abiertos de Uruguay.
