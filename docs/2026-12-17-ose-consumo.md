# OSE: consumo de agua y conexiones de agua y saneamiento (17/12/2026)

## Por qué

El issue #80 pide los tres datasets de OSE con la misma forma mes × departamento × tarifa, publicados
en el CKAN propio de OSE (`https://datos.ose.com.uy/api/3/action/`) y cosechados por el catálogo
nacional. El paquete ya leía `ose` (calidad del agua potable) de ese mismo CKAN; faltaba el consumo y
las conexiones.

## Lo medido

Medido el 2026-12-17 (hora de Montevideo) con `package_show` y descarga directa desde
`datos.ose.com.uy`. Licencia `dag-uy`, `datastore_active` en los tres datasets, `metadata_modified`
2026-12-07. Los tres declaran en `extras` «Frecuencia de actualización: Mensual», aunque la ficha no
la muestra a simple vista.

| Dataset (slug) | Recurso (archivo) | Filas | Líneas | Bytes | sha256 |
|---|---|---:|---:|---:|---|
| `facturacion-y-consumo` | «Consumos en m3 por departamento» (`consumos_m3_departamento.csv`) | 9.044 | 9.045 | 372.773 | `c8b82037e12e4bbb66ed6de90ac420ece912b4527ecf1568f6ee211f418b0448` |
| `conexiones-de-agua` | `conexiones_uh_agua.csv` | 7.461 | 7.462 | 411.663 | `94b7faf0c87ced1cd2f5773827b85a5f598920d096e539890e55741fdbaca997` |
| `conexiones-de-saneamiento` | `conexiones_uh_saneamiento.csv` | 6.926 | 6.927 | 379.604 | `4b0c21ba41d74625eb0d1887bf0388c180eaf0cff280ada09ee19d8ddaa5f168` |

Las tres tablas son CSV UTF-8, delimitador `;`, fin de línea CRLF, encabezado y campos de texto
entrecomillados, fechas `YYYY/MM/DD` e importes enteros. El último mes publicado en los tres es
**2026-11**.

| Archivo | Rango | Meses | Departamentos | Tarifas |
|---|---|---:|---:|---|
| `consumos_m3_departamento.csv` | 2017-01 a 2026-11 | 119 | 19 | 4: Comercial, Industrial, Oficial, Residencial |
| `conexiones_uh_agua.csv` | 2019-01 a 2026-11 | 95 | 19 | 5: las cuatro más «Otros» (241 filas en 15 departamentos) |
| `conexiones_uh_saneamiento.csv` | 2019-01 a 2026-11 | 95 | 18: **sin Montevideo** | 5: las cuatro más «Otros» (86 filas en 11 departamentos, desde 2025-01) |

La clave `(mes, departamento, tarifa)` es única en los tres archivos, pero las combinaciones no
forman un producto cartesiano: agua trae 77 a 81 filas por mes y saneamiento 72 a 83, mientras que
consumo trae las 76 filas de 19 departamentos por 4 tarifas en todos los meses.

Ejemplos verificados de 2017-01, 2019-01 y 2026-11:

- Consumo Salto 2017-01: Comercial 13.117 m3, Industrial 178, Oficial 13.971, Residencial 393.301.
- Consumo Salto 2019-01: 11.879 / 700 / 23.033 / 399.047. Salto 2026-11: 13.387 / 222 / 21.966 / 368.384.
- Agua Salto 2019-01: Comercial 1.703 conexiones / 1.909 unidades habitacionales; Residencial 34.068
  / 35.856; `FECHA_FOTO=2019/02/02`. Agua Salto 2026-11: Residencial 39.876 / 42.638; foto
  `2026/12/01`.
- Saneamiento Artigas 2019-01 Residencial: 12.276 / 12.667; 2026-11: 14.511 / 14.918.
- Agua Montevideo 2019-01 «Otros»: 1 conexión y 0 unidades habitacionales; ese cero se conserva.

### Metadatos

Cada dataset trae su CSV de metadatos; el lector los valida y no inventa las definiciones:

| Archivo | Codificación | Columnas | sha256 |
|---|---|---|---|
| `metadatos_consumos_m3_departamento.csv` | **ISO-8859-1 (latin-1)** | `nombre_de_atributo;descripcion;tipo_de_dato;recurso_relacionado` | `e66452820e5a116ba4512edc70995049b234834fb4fa434115563b2d9c81da3f` |
| `metadatos_conexiones_agua.csv` | UTF-8 | `nombre_de_atributo;descripcion;tipo_de_dato;informacion_adicional;recurso_relacionado` | `ed0a7310f8fd6bfd3eb3715fde75784f9c0a3976a297f98dda319ba029d4f4a3` |
| `metadatos_conexiones_saneamiento.csv` | UTF-8 | ídem agua | `06c0fc353298095d1e8802545a4143181b6249e29d7a7f5d92efb73b70fca27d` |

Lo que dicen:

- `FECHA_MES`: primer día del mes según la fecha de emisión de la factura (consumo) o mes de
  referencia (conexiones).
- `CONSUMO`: agua potable expresada en **metros cúbicos (M3)**.
- `CANT_CONEX_ACTIVAS`: total de **conexiones activas** del mes, departamento y tarifa.
- `CANT_UNID_HABITACIONALES`: total de **unidades habitacionales vinculadas a las conexiones** del
  mes, departamento y tarifa. No es lo mismo que una conexión y el lector no las suma.
- `FECHA_FOTO`: día en que se **extrajo** la información; no es el mes de referencia. En ambos
  archivos de conexiones hay una fecha por mes (`2019/02/02` para 2019-01 y `2026/12/01` para
  2026-11).
- `TARIFA`: la descripción de conexiones enumera «Comercial, Industrial, Oficial, Residencial y
  Otros».

## Las trampas

1. **Siete consumos negativos y dos ceros.** Medidos: Canelones Oficial 2017-10 -118.033; Florida
   Oficial 2019-06 -3.698; Rivera Oficial 2020-11 -76.938; Rocha Oficial 2021-02 -126; Treinta y
   Tres Oficial 2021-02 -43; Treinta y Tres Industrial 2021-08 -3.037; Cerro Largo Comercial 2022-06
   -90.678; ceros en Artigas y Río Negro Industrial 2021-02. El lector los conserva y `resumen()` los
   cuenta; no los corrige ni rechaza el archivo entero. Mínimo -118.033, máximo 5.557.826 (Montevideo
   Residencial 2020-12).
2. **La quinta tarifa «Otros».** No está en las cuatro que enumera el issue, pero existe en los
   archivos de conexiones. Consumo acepta solo las cuatro; conexiones acepta las cinco y el resumen
   muestra el reparto por tarifa.
3. **Saneamiento no publica Montevideo.** Tiene 18 departamentos; la ausencia no se rellena con
   ceros, y una combinación que falta es ausencia de dato.
4. **`FECHA_FOTO` no es `FECHA_MES`.** Es el día de extracción y se devuelve en su propia columna.
5. **El dataset de consumo trae ~86 zips mensuales «Facturación y consumo – <mes> <año>» y un
   `metadatos_facturacion_y_consumo.csv` ajeno.** El lector elige el recurso por el nombre exacto del
   archivo, así que no entran; la URL se resuelve con `package_show` del CKAN de OSE.
6. **El metadato de consumo está en ISO-8859-1.** Leerlo como UTF-8 falla en «día» y «emisión»; los
   de conexiones sí son UTF-8.
7. **Consumo empieza en 2017-01; conexiones empiezan en 2019-01.** Las dos series de conexiones
   tienen 95 meses y el consumo 119.

## Lo que hace el lector

`src/uydatos/ose_consumo.py`:

- `recursos_vigentes()` resuelve los seis recursos (tres CSV y tres metadatos) por `package_show` del
  CKAN de OSE y nombre exacto de archivo.
- `descargar(destino)` baja los seis archivos con los nombres de la fuente.
- `leer_consumo(ruta, *, departamento, tarifa, desde, hasta)` devuelve filas con las columnas
  `mes, departamento, tarifa, consumo_m3`; `leer_conexiones(...)` devuelve
  `mes, departamento, tarifa, conexiones_activas, unidades_habitacionales, fecha_foto`. `leer(ruta)`
  reconoce el esquema por el encabezado. Los filtros de departamento, tarifa y rango de meses
  (`AAAA-MM`, `AAAA-MM-DD`, `AAAA/MM/DD` o `date`) son inclusivos y rechazan dominios desconocidos,
  rangos al revés y filtros sin filas.
- `leer_metadatos(area, ruta)` valida columnas, codificación y definiciones oficiales.
- `resumen(filas)` declara la unidad `m3`, los extremos de cada conteo por separado y las trampas
  contadas (`negativos`, `ceros`, `fecha_foto_min/max`, `filas_sin_unidades_habitacionales`).
- `sello(clave, ruta, filas=..., url=...)` cierra con `procedencia.sello`.
- `python -m uydatos.ose_consumo bajar|recursos|filas|resumen|metadatos`.

Las fixtures `tests/fixtures/ose_*` son recortes literales de los archivos reales (encabezado,
CRLF, comillas y valores medidos) con las muestras de 2017-01, 2019-01, 2026-11 y las trampas.
