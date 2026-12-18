# Intendencia de Montevideo: lo medido el 17/12/2026

Medición previa a los lectores de la Intendencia (issues #39, #40, #53, #54, #72, #73, #77, #78, #82
a #90). Ninguno de esos issues pudo medir la fuente porque el host no estaba al alcance. Cada número
de acá sale de bajar el archivo real el 17/12/2026; lo que no se midió va como «sin medir».

## 1. Cómo se midió

- Las URLs vigentes salen de `package_show` del catálogo nacional (`catalogodatos.gub.uy`).
- Cada archivo se bajó con `curl` y se leyó con Python (`csv`, `zipfile`). Las muestras de los
  archivos grandes son **parciales**: se cortaron a los 8 o 25 segundos, y lo que se afirma de ellas
  es sobre las filas leídas, no sobre el archivo entero. Se dice cuál es cuál.
- **Sin medir:** el conteo vehicular (ZIP de 61 MB), los viajes del STM (ZIP de 324 MB) y el
  cuatrimestral de contenedores (123 MB). Solo se midieron sus cabeceras HTTP.

## 2. Lo que vale para todos los lectores de la Intendencia

| Hecho | Medido | Consecuencia |
|---|---|---|
| **Los archivos estáticos ignoran `Range`** | `/dataset/<id>/resource/<id>/download/...` responde 200 con el archivo entero y sin `Accept-Ranges`: playas, residuos, reclamos, conteo vehicular, STM y contenedores. | `red.bajar` no puede retomar una bajada cortada (#96 cae a rebajar entero). |
| **Las vistas dinámicas sí aceptan `Range`** | `/vistas/limnigrafos`, `/vistas/pluviometros_dia_actual`, `/vistas/aliviaderos`, `/vistas/nivel_tanques_agua` y `/vistas/levantes-contenedores` responden 206 con `Accept-Ranges: bytes`. | Son las únicas que se pueden retomar. Pesan de 28 a 560 KB. |
| **El servidor es lento y a ratos se cuelga** | Un CSV de 41 KB tardó 8 s; 1,3 MB de ozono tardaron 25 s (unos 50 KB/s). Cinco de las 22 primeras bajadas no llegaron en 8 s y respondieron al reintento. | Hace falta un timeout de inactividad, no solo el de 180 s por lectura. Es el punto 1 de #36. |
| **UTF-8, coma y fin de línea LF** | Todos menos efluentes (ver 3.9), en la parte leída de cada uno (los primeros 4 a 200 KB). Sin BOM. | Un solo lector de CSV alcanza. |
| **Los archivos no vienen ordenados por fecha** | Playas, residuos, enterococos y cuerpos de agua empiezan por lo más reciente y terminan en lo más viejo. | Un lector no puede tomar «la última fila» como «el último dato». |
| **Una celda vacía es «sin dato»** | PM 2,5, ozono, NO2, UV, playas, cuerpos de agua. | Nunca cero. |

## 3. Fuente por fuente

### 3.1. Playas, calidad del agua (#39)

`datos_de_calidad_de_agua_en_playas.csv`, 2,1 MB. Muestra de 835 KB (10.015 filas de 2020-01-20 a
2026-12-14, no es el archivo entero).

- Columnas: `fecha_muestra, desc_abreviada_punto, desc_lugar_muestreo, playa, coliformes, salinidad,
  temperatura, enterococos, cianobacterias, turbidez, ph, tipo`.
- **22 puntos** en la muestra. `tipo` es `Representativo` (8.398) o `No Representativo` (1.617): el
  lector no debe mezclarlos sin decirlo.
- `cianobacterias` **no es numérica**: `Ausencia` (9.628), `Presencia` (249), `Espuma` (11).
- Vacíos en la muestra: `enterococos` 1.670, `coliformes` 1.018, `ph` 8.856 (de 10.015).
- **No aparecen valores tipo `<10`** en la muestra: las celdas son números o están vacías.
- Las medias geométricas (`media_geometrica_de_enterococos_en_playas.csv`, 28 KB, 516 filas) traen
  `fecha_desde, fecha_hasta, desc_abreviada_punto, desc_lugar_muestreo, playa, mg5`. La de coliformes
  no se bajó (se modificó el 2026-11-06).
- El dataset **no publica la decisión de habilitación** de cada playa: solo los análisis.

### 3.2. Residuos retirados por playa (#90)

41 KB, 1.162 filas, `fecha,playa,sector,kg_retirados`, de 2023-01 a 2026-11. 25 playas.

- **Hay (mes, playa) repetidos**: `2026-10 PLAYA BUCEO`, `2025-03 PLAYA BUCEO` y `2025-03 PLAYA
  RAMIREZ`, cada uno dos veces. Son tres, no uno. Cuál vale está sin resolver.
- Una fila tiene `sector` vacío (`Este` 684, `Oeste` 477, vacío 1).
- Los nombres vienen en mayúsculas con prefijo (`PLAYA BUCEO`), mientras que el monitoreo de agua
  usa `Buceo`/`Ramirez`: unir con #39 exige una tabla de equivalencias.

### 3.3. Calidad del aire: PM 2,5, ozono y NO2 (#40)

CSV de un cuatrimestre cada uno, datos **por minuto**. Muestras parciales.

- PM 2,5: `fecha,pm2_5,estacion,longitud,latitud`. Estaciones vistas: Curva de Maroñas y Museo
  Romántico. 58.082 filas leídas (2026-09-01 a 2026-10-05), **11.169 vacías**.
- Ozono: `fecha,o3,estacion,longitud,latitud`. Estaciones vistas: Colón y Curva de Maroñas. 24.146
  filas leídas (hasta 2026-09-12), 7.890 vacías.
- **NO2 casi no tiene datos**: 135.928 filas leídas (2026-09-01 a 2026-12-16), **134.469 vacías**
  (99 %). Una sola estación, Curva de Maroñas. Es un archivo que existe pero casi no mide.
- Sin valores negativos en ninguno de los tres.

### 3.4. Polen y esporas (#53)

`medidas_de_monitoreo_2026.csv`, 148 KB, 508 filas, **60 columnas**, de 2026-02-24 a 2026-12-10.

- Es un formato **ancho**: `id, tipo_muestra, longitud, latitud, nombre, fechahora_muestra,
  fecha_muestra, nivel` y después, por cada taxón, `<taxón>_nombre, _concentracion, _tiempomuestreo,
  _nivel`.
- `tipo_muestra`: `hongos` (173), `polenarboles` (169), `polenhierbas` (166).
- **La fuente sí publica un nivel** (`bajo` 238, `medio` 145, `alto` 125), por muestra y por taxón.
  El issue suponía que no había umbrales: no hace falta inventar ninguno, se usa el que viene.
- Por las dos primeras filas, los taxones cambian según el tipo de muestra y las columnas de los que
  no aplican vienen vacías. No se midió el resto.

### 3.5. Radiación UV (#54)

- `radiacion_solar_09_2026_12_2026.csv`: `fecha_medida,indice_uv`, **472 filas**, de 2026-09-09
  11:46 a **2026-09-11 11:45**. Máximo 6,663. Cadencia de unos 3 minutos.
- **No hay un solo dato después del 2026-09-11**, aunque el archivo se «modificó» el 2026-12-16.
- `radiacion_solar_05_2026_08_2026.csv` (12 bytes) trae literalmente `datos` / `vacio`: es un
  centinela de texto, no un CSV sin filas.
- Resultado: de mayo a agosto no hay datos, y de septiembre solo los del 9 al 11. El archivo de enero
  a abril pesa 642 KB (parece normal) y no se leyó. El lector debe decir «sin datos desde el
  2026-09-11», no devolver una serie vacía.

### 3.6. Limnígrafos, aliviaderos y tanques (#72, #78, #88)

Los tres comparten esquema: `fecha,nombre,longitud,latitud,nivel`.

- **Limnígrafos**: solo **2 estaciones** (`Amezaga` y `Ejido y La Paz`). Sin niveles vacíos en la
  muestra de 55.543 filas.
- **Aliviaderos**: no son eventos de descarga. Son **3 sensores de nivel** en Punta Carretas
  (`Nivel Marea Pta Carretas`, `Nivel Pta Carretas Este`, `Nivel Pta Carretas Oeste`). `nivel` está
  **vacío en la mitad de las filas** (38.883 de 78.463 leídas; en la vista de 24 h viene como la
  palabra `null`). Nada indica cuándo hubo una descarga: esa regla no existe en la fuente.
- **Tanques**: en sus primeras filas la vista de 24 h trae `Goes` y `Viera`, con `nivel` en metros; `Viera` marcaba 0. Los 7 tanques del issue no se verificaron.
- La vista de 24 h tiene coordenadas con 13 decimales; los archivos anuales, con 6.
- La URL rota del catálogo (`.../vistas/aliviaderos?format?csv`) **responde igual, pero en JSON**
  (una lista de objetos, 297 KB, contra 186 KB del CSV correcto).
- Tamaños de la vista de 24 h: limnígrafos 28 KB, aliviaderos 186 KB, tanques 262 KB.

### 3.7. Pluviómetros (#77)

- Columnas: `estacion_id,estacion_descripcion,fecha_medida,ubicacion_lon,ubicacion_lat,
  precipitacion_crudo,precipitacion,estado_medida,observacion`.
- **18 estaciones** en el cuatrimestral (muestra de 25.489 filas, parcial).
- `estado_medida` es siempre `VALIDADA`. `observacion` trae `No Lluvia` (1.003 filas) y `El valor
  registrado corresponde a tareas de mantenimiento` (213).
- Las marcas de tiempo son **irregulares, al segundo** (`00:00:17`, `00:00:21`): no hay una cadencia
  fija de 5 minutos.
- Los años 2019 a 2023 son `.rar` por el nombre de archivo (`pluviometros_2023.rar`), aunque el catálogo los marca como ZIP. No se bajaron.

### 3.8. Cuerpos de agua, arroyos (#73)

100 KB, 1.146 filas, de **2012-01-04 a 2026-07-29**.

- Columnas: `fecha,estacion_muestreo,nombre_arroyo,temperatura,ph,ce,od,dbo,dqo,sst,amonio_n_nh4,
  fosforo_total,nitrogeno_total,cromo,plomo,coliformes_fecales,nh3,isca,tensoactivos`.
- **32 estaciones y solo 4 arroyos**, no los 65 puntos de la ficha. Cerca de 84 filas por año.
- **El ISCA viene calculado** (`isca`), aunque vacío en 380 filas. `tensoactivos` vacío en 674,
  `nh3` en 47, `od` en 43, `coliformes_fecales` en 22.
- En `isca`, `od`, `coliformes_fecales`, `tensoactivos` y `nh3` todos los valores no vacíos son
  numéricos: **no aparece ningún «menor que el límite»**. Las otras columnas no se revisaron.

### 3.9. Efluentes industriales (#83)

`datosabiertosuei-2026-11.csv`, 9,7 KB, 33 filas, **34 columnas**, Latin-1, con comillas.

- Un nombre de columna es `PADRON,N,11,0`: tiene comas adentro (va entre comillas) y parece un resto
  de formato dBase. Hay que leerlo con un lector de CSV que respete las comillas, no con `split(",")`.
- Las fechas son `dd/mm/aa` (`03/11/26`).
- Las celdas no medidas son vacías.
- Los nombres de archivo **no siguen un solo patrón**: `datosabiertosuei-2026-11.csv`,
  `datosabiertosuei-2026-1.csv` (sin cero), `datosabiertos-2021-12.csv`, `da_uei_2013-2018.csv`. Se
  resuelven por catálogo, no por nombre.

### 3.10. Conteo de bicicletas (#86)

`conteo_ciclovia_2026.csv`, 159 KB, 8.074 filas: `fecha,hora,hacia_ciudad_vieja,hacia_tres_cruces`.

- **Es horario, no cada 5 minutos**, y trae **dos sentidos** por fila.
- Sin duplicados ni celdas vacías. Pero hay **344 días distintos** entre 2026-01-01 y 2026-12-16
  (350 días): faltan 6 días enteros. Un día sin fila es «sin dato», no cero bicis.
- La ficha no dice qué intersección es.

### 3.11. Reclamos del SUR (#85)

`reclamos.zip`, **44,6 MB**, con un solo `Reclamos.csv` de **308 MB** y **1.729.654 filas**.

- Columnas: `NUMERO_RECLAMO, FECHA_INGRESO_RECLAMO, CODIGO_ESTADO, DESC_ESTADO,
  FECHA_DESDE_EN_ESTADO, CODIGO_AREA, DESC_AREA, CODIGO_GRUPO, DESC_GRUPO, CODIGO_TIPOPROBLEMA,
  DESC_TIPOPROBLEMA, LATITUD, LONGITUD`. UTF-8, separador coma.
- **Las coordenadas vienen en grados (`LATITUD`, `LONGITUD`), no en UTM.** El metadato oficial
  (`metadata.txt`) todavía describe `COORD_X`/`COORD_Y` en SIRGAS2000 / UTM 21S, que no existen en el
  archivo. El issue proponía convertir UTM; **no hace falta**.
- Hay un reclamo con `FECHA_INGRESO_RECLAMO` del 2015-12-31, anterior a los «desde 2016-11» de la
  ficha.
- El archivo declarado como CSV es un ZIP, y el metadato describe columnas que ya no existen.

### 3.12. Contenedores (#89)

- Vista de 24 h: `fecha_datos,cod_recorrido,posicion,dias_sin_levantar,longitud,latitud`, 560 KB,
  con `Range` (206).
- El cuatrimestral de 123 MB **ignora `Range`** y **no se leyó**.

### 3.13. Conteo vehicular (#82) y viajes del STM (#84)

**Sin medir el contenido.** Solo cabeceras: conteo de diciembre 2026, 61.069.759 bytes; STM de
noviembre 2026, 324.330.923 bytes. Los dos ignoran `Range`. Las columnas son las que listan los
issues, sin verificar.

## 4. Correcciones a los issues

| Issue | Decía | Es así |
|---|---|---|
| #85 | Las coordenadas vienen en UTM y hay que convertirlas | Vienen en grados; el metadato está desactualizado |
| #86 | Conteo cada 5 minutos | Es horario, con dos sentidos, y le faltan 6 días de 2026 |
| #78 | Histórico de aliviaderos, con una regla por deducir | Son 3 sensores de nivel en Punta Carretas, medio vacíos; no hay noción de descarga en la fuente |
| #73 | 65 puntos de monitoreo | 32 estaciones y 4 arroyos; el ISCA sí viene calculado |
| #53 | La ficha no publica umbrales de concentración | Cada muestra trae su `nivel` (bajo, medio, alto) |
| #54 | El radiómetro mide mucho menos desde mayo | No hay datos desde el 2026-09-11, y la ventana de mayo a agosto es un centinela de texto |
| #72 | Estaciones no especificadas | Son dos: Amezaga y Ejido y La Paz |
| #90 | Un (mes, playa) repetido | Son tres, y una fila sin sector |
| #40 | Tres contaminantes con datos minutales | NO2 está vacío en el 99 % de las filas y tiene una sola estación |
| #39 | Valores tipo `<10` por resolver | No aparecen en la muestra; `cianobacterias` es texto categórico |

## 5. Lo que queda sin medir

- El contenido del conteo vehicular, del STM y del cuatrimestral de contenedores.
- El archivo completo de playas (se leyó una muestra) y la media geométrica de coliformes.
- Los metadatos de playas, pluviómetros, polen y efluentes (`.txt` y `.csv` aparte).
- Cuánto tarda el servidor en otros horarios: las latencias de este documento son de una sola tarde.
