# Fichas de los lectores

Una página por lector del manifiesto, generada con `python scripts/generar_fichas.py`
desde `fuentes.FUENTES`, `docs/fuentes.json`, `docs/licencias.json` y el README.
No sale a la red.

| Lector | Tipo | Medido | Trampa |
|---|---|---|---|
| [`aliviaderos`](fichas/aliviaderos.md) | `catalogo` | 2026-12-18 | No son descargas sino tres sensores de nivel; la marea dejó de reportar en 2026, hay instantes con dos valores distin… |
| [`ancap`](fichas/ancap.md) | `catalogo` | 2026-10-17 | Las columnas Unidad y Valor vienen invertidas, y el archivo apila publicaciones. |
| [`ancap_gas`](fichas/ancap_gas.md) | `catalogo` | 2026-12-28 | Dos filas (2023-02 y 2023-03, LITORAL) vienen con 5 campos: falta TransporteInterrumpible y el 5.º es GasConsumido (s… |
| [`ancap_ventas`](fichas/ancap_ventas.md) | `catalogo` | 2026-10-17 | La columna Unidad mezcla miles de m³ con toneladas, y el archivo es una ventana móvil de cinco años con huecos en el … |
| [`anep_egresos`](fichas/anep_egresos.md) | `url` | 2026-12-24 | Primaria trae decimales de Excel, los años 2020 y 2021 vienen como «2020 (b)» y «2021 (b)», MONTEVIDEO está en mayúsc… |
| [`arce_adjudicaciones`](fichas/arce_adjudicaciones.md) | `url` | 2026-12-14 | El RSS corta en 1.000 publicaciones sin avisar (sin inciso son cuatro días); el monto puede ser una tarifa (1,00 HORA… |
| [`arce_llamados`](fichas/arce_llamados.md) | `url` | 2026-12-13 | El plazo no es un campo del RSS: va escrito en `description` con entidades HTML; un organismo inexistente contesta un… |
| [`arroyos_montevideo`](fichas/arroyos_montevideo.md) | `catalogo` | 2026-12-18 | La fuente no declara unidades, trae 32 de los 65 puntos de la ficha, `nombre_arroyo` es el curso de la cuenca, el ISC… |
| [`bcu`](fichas/bcu.md) | `url` | 2026-10-17 | Una respuesta de error se guarda igual y parece un mes sin cotización. |
| [`bps_observatorio`](fichas/bps_observatorio.md) | `url` | 2026-12-13 | El menú trae días conmemorativos y nodos de prueba; de los 118 bloques de los paneles solo 16 devuelven datos (el res… |
| [`bps_valores`](fichas/bps_valores.md) | `url` | 2026-12-09 | Un año sin datos devuelve la tabla actual sin error (el salario mínimo de 1991 sería el de 2026), el servidor respond… |
| [`camara_granos`](fichas/camara_granos.md) | `url` | 2026-12-24 | La URL cambia dos veces por semana y la página apila todos los años; la fila 2 trae las fechas y la etiqueta del día … |
| [`camara_raciones`](fichas/camara_raciones.md) | `url` | 2026-12-24 | La URL es AAAA.MM.DD.xlsx (2025 trae un guion colgando); las celdas son texto «USD 0.492» o coma decimal; USD 0.000 e… |
| [`capas`](fichas/capas.md) | `url` | 2026-12-13 | La capa «balnearios» son 1.110 planos de fraccionamiento de 206 balnearios, con nombres de propietarios que no se pid… |
| [`catalogo`](fichas/catalogo.md) | `url` | 2026-10-17 | Las URLs de descarga cambian cuando el organismo resube un archivo. |
| [`censo`](fichas/censo.md) | `url` | 2026-11-21 | Datos ponderados: la capa de localidades trae otra cifra para la misma localidad (Salto 112.527 acá, 114.043 en la ca… |
| [`ciclovia`](fichas/ciclovia.md) | `catalogo` | 2026-12-28 | Es un solo punto de conteo. Un día sin filas no es un día sin bicicletas, y hay horas de día en cero que parecen cort… |
| [`comap`](fichas/comap.md) | `url` | 2026-12-30 | Es la recomendación, no la aprobación ni lo exonerado; un solo proyecto es el 78 % de la inversión de 2025; la hoja d… |
| [`compras`](fichas/compras.md) | `catalogo` | 2026-10-17 | Un solo ítem es el 77% de lo adjudicado en pesos en 2024 (y otro el 53% en 2025), con cantidad × precio imposible. El… |
| [`dgi_tasas`](fichas/dgi_tasas.md) | `url` | 2026-12-13 | La tabla HTML trae el año en curso completo (diciembre incluido por adelantado), el período sale de la vigencia «01 a… |
| [`dgi_vencimientos`](fichas/dgi_vencimientos.md) | `url` | 2026-12-09 | Las celdas dicen «22» y el mes está en la columna; el `data-title` de CEDE y NO CEDE está corrido una columna; el ast… |
| [`diea_anuario_existencias`](fichas/diea_anuario_existencias.md) | `url` | 2026-12-24 | El XLSX está formateado para imprimir (título combinado, cabecera con la columna A vacía, bloques vacunos y ovinos co… |
| [`diea_tierra`](fichas/diea_tierra.md) | `catalogo` | 2026-12-09 | El CSV de compraventas no trae el departamento y parte los decimales (coma); el semestre 999 es sin dato y se suma al… |
| [`dinagua`](fichas/dinagua.md) | `url` | 2026-12-09 | Cada estación llega partida en trozos de un día que se repiten (3 de 803 lecturas con valor distinto), el -999.0 es s… |
| [`efluentes_im`](fichas/efluentes_im.md) | `catalogo` | 2026-12-18 | Un número es a veces el límite de detección y un 0 en un metal es «no detectable» (lo dice el metadato), el esquema c… |
| [`elecciones`](fichas/elecciones.md) | `catalogo` | 2026-10-17 | Los observados no están en cada mesa: se escrutan en mesas especiales sin habilitados ni localidad. Sumar todo da el … |
| [`espacios_culturales`](fichas/espacios_culturales.md) | `catalogo` | 2026-12-23 | 183 de las 249 filas son espacios descentralizados: sin filtrar por tipo, lo más cercano casi nunca es una biblioteca… |
| [`feriados`](fichas/feriados.md) | `offline` | 2026-11-27 | El 19/4, el 18/5 y el 12/10 se observan el lunes más cercano (Ley 16.805): el 18/05/2027 es martes y el feriado es el… |
| [`funcionariado_im`](fichas/funcionariado_im.md) | `catalogo` | 2026-12-21 | Dos tablas anuales sin PII cuyos totales por mes no coinciden (2026-01: 7.977 contra 7.998); el año y la tabla salen … |
| [`hojas`](fichas/hojas.md) | `archivo` | 2026-10-17 | El formato que declara el catálogo miente: 23 de 24 recursos «XLS» son XLSX. El motor sale de la firma del archivo, n… |
| [`ibge`](fichas/ibge.md) | `url` | 2026-10-17 | La tabla trae varias variables; una variación leída como índice no da error. |
| [`ideuy`](fichas/ideuy.md) | `url` | 2026-10-17 | Ante lo que no encuentra devuelve el centro de la localidad, una puerta vecina u otra calle, sin error. |
| [`impo_normas`](fichas/impo_normas.md) | `url` | 2026-12-13 | Un número inexistente contesta 200 con HTML (no 404), el JSON no es UTF-8 sino ISO-8859-1, y la búsqueda por texto ya… |
| [`impo_valores`](fichas/impo_valores.md) | `url` | 2026-12-09 | El HTML deja celdas sin cerrar (correrían las columnas), la página es iso-8859-1, hay 9 celdas con typos, los valores… |
| [`ina`](fichas/ina.md) | `url` | 2026-10-27 | El id es de serie, no de estación: la estación 283 «CONCORDIA (DNCPVN-61…)» es de Brasil, el API responde 200 con cue… |
| [`inac_dressing_semanal`](fichas/inac_dressing_semanal.md) | `url` | 2026-12-24 | La hoja Grafico es un pivote truncado solo de Novillos; Dressing = R4/R3 - 1 (negativo) y no el %; Semana, Año, Trime… |
| [`inac_faena_semanal`](fichas/inac_faena_semanal.md) | `url` | 2026-12-24 | Dos hojas (Bovinos y Ovinos, sin porcinos) y 26 columnas de las que solo 8 tienen datos; 5 filas con fechas incoheren… |
| [`inac_hacienda`](fichas/inac_hacienda.md) | `url` | 2026-12-09 | La columna Fecha no coincide con Año y Mes en 37 de 88 filas, el mes viene como «Set» y «set», la cabecera es de dos … |
| [`inac_hacienda_semanal`](fichas/inac_hacienda_semanal.md) | `url` | 2026-12-24 | Cinco hojas con tres layouts y hasta 16.384 columnas declaradas; una fecha en texto (31/02/2021) en NOVILLO se saltea… |
| [`inac_imex_semanal`](fichas/inac_imex_semanal.md) | `url` | 2026-12-24 | Dos cabeceras y tres columnas vacías bajo OTROS PRODUCTOS; semanas sabados corridas (años de 53), la fecha de actuali… |
| [`inac_novillo_tipo`](fichas/inac_novillo_tipo.md) | `url` | 2026-12-24 | Es un .xls con fechas seriales de Excel, cabecera de ocho filas y el total no siempre suma las dos partes (±1 USD en … |
| [`inac_novillo_tipo_2`](fichas/inac_novillo_tipo_2.md) | `url` | 2026-12-24 | Es un .xls con fechas seriales de Excel y cabecera de ocho filas; el total no cierra al centavo con las dos partes en… |
| [`inac_rhe`](fichas/inac_rhe.md) | `url` | 2026-12-24 | La URL fechada serie-rhe-DD-MM-AAAA.xlsx cambia cada semana (la fecha del nombre es el fin de semana, no el inicio); … |
| [`inale_leche`](fichas/inale_leche.md) | `url` | 2026-12-09 | La URL del .xls lleva el año y mes de subida y cambia cada mes; los sólidos son una cuenta (litros x 1,03 x (grasa + … |
| [`inale_poder_compra`](fichas/inale_poder_compra.md) | `url` | 2026-12-24 | La URL del .xlsx cambia con el año y mes de subida; la hoja Poder de Compra tiene dos bloques lado a lado (pesos y dó… |
| [`inale_precio_industria`](fichas/inale_precio_industria.md) | `url` | 2026-12-29 | La página «precio en tambo» enlazó este archivo por error hasta diciembre de 2026, con un mes más que la página de la… |
| [`indec`](fichas/indec.md) | `url` | 2026-10-17 | La API sigue sirviendo las bases 2003 y 2008, discontinuadas. |
| [`ine_ech`](fichas/ine_ech.md) | `url` | 2026-12-13 | La hoja declara 16.384 columnas y leerla sin tope pide 1,8 GB; las tres frecuencias están apiladas y el trimestre no … |
| [`ine_icc`](fichas/ine_icc.md) | `url` | 2026-12-09 | La serie desde 1976 es la de participación pública, no el índice general (nace en 2023); hay una serie oficial y otra… |
| [`ine_ims`](fichas/ine_ims.md) | `url` | 2026-12-09 | Es un .xls con fechas como seriales de Excel, base julio 2008 = 100 para toda la serie, los últimos meses redondeados… |
| [`ine_ipc`](fichas/ine_ipc.md) | `url` | 2026-12-09 | Base octubre 2022 = 100 para toda la serie (1937 vale 1,6e-7); la hoja no es una tabla limpia y un mes que falta romp… |
| [`ine_ippn`](fichas/ine_ippn.md) | `url` | 2026-12-18 | Cuatro meses vienen como texto («set-26») y el secreto estadístico es «(s)», que no es un cero. |
| [`inia`](fichas/inia.md) | `catalogo` | 2026-12-23 | El día va de 9:00 a 9:00; un vacío es nulo, no cero. |
| [`inia_grilla`](fichas/inia_grilla.md) | `catalogo` | 2026-12-09 | El recurso «ANR 2022» baja el archivo de PAD, el IBH de 2003 viene vacío, el formato (id, coordenadas) cambia entre a… |
| [`interconsultas_im`](fichas/interconsultas_im.md) | `catalogo` | 2026-12-31 | 2023-03-01, Jose P. Varela: resueltas=-4 con asistidas=9 (la suma cierra y la fila se conserva marcada). El nombre de… |
| [`inumet`](fichas/inumet.md) | `catalogo` | 2026-10-17 | La columna estacion_id trae el nombre y puede traer el texto de un error del servidor; la hora es UTC, no local. |
| [`inumet_avisos`](fichas/inumet_avisos.md) | `url` | 2026-12-09 | El texto viene escapado dos veces (`&nbsp;` hace de separador de párrafos), `active` es texto y `due_date` no trae ho… |
| [`limites`](fichas/limites.md) | `url` | 2026-10-17 | Hay 20 polígonos de departamentos: uno es el límite contestado con Brasil, con el código de Artigas. Sin srsName=EPSG… |
| [`limnigrafos`](fichas/limnigrafos.md) | `catalogo` | 2026-12-18 | El cero de cada estación es un piso (el de Ejido y La Paz cambió en 2025), hay años enteros con una línea plana y hue… |
| [`lluvia_montevideo`](fichas/lluvia_montevideo.md) | `catalogo` | 2026-12-18 | El valor es un acumulado diario que se reinicia a las 00:00 (no se suma), la unidad no está declarada y los años 2019… |
| [`mef_deuda`](fichas/mef_deuda.md) | `url` | 2026-12-23 | El nombre del XLSX cambia cada trimestre y se resuelve en la página de la UGD; las etiquetas están en la columna B co… |
| [`mides`](fichas/mides.md) | `catalogo` | 2026-10-17 | El CSV viene en cp1252, no en UTF-8: leerlo mal convierte la ñ en basura y no falla. |
| [`miem_electricidad`](fichas/miem_electricidad.md) | `catalogo` | 2026-12-20 | El CSV está en latin-1 (`AÑO`), las celdas vacías de biomasa, eólica y solar son `None` y no cero, y XLSX, CSV y XML … |
| [`mtop_omnibus`](fichas/mtop_omnibus.md) | `catalogo` | 2026-12-19 | El CSV viene en cp1252 (`Bº. LAS FLORES`, `EL NORTEÑO`), `Id.Turno` se repite en cada parada (1.203 turnos en 8.300 f… |
| [`observatorio`](fichas/observatorio.md) | `url` | 2026-10-17 | La copia del catálogo quedó en 2019; la página viva llega a 2024. Dos formatos de número (las páginas viejas usan pun… |
| [`opp_fdi`](fichas/opp_fdi.md) | `url` | 2026-12-14 | Un departamento o año sin datos devuelve una página válida con todo en 0; un mes que no terminó viene en 0 y no vacío… |
| [`ose`](fichas/ose.md) | `catalogo` | 2026-10-25 | El separador decimal se parte por localidad (35.062 de los 35.070 pH con punto son de Montevideo), el 93,7% de los va… |
| [`ose_consumo`](fichas/ose_consumo.md) | `catalogo` | 2026-12-17 | Siete consumos negativos y dos ceros; las conexiones traen una quinta tarifa «Otros»; saneamiento no publica Montevid… |
| [`ose_metropolitano`](fichas/ose_metropolitano.md) | `catalogo` | 2026-12-28 | La conductividad se mide; los cloruros y el sodio se estiman con ella. Hay sodios negativos publicados, y entre enero… |
| [`ose_reservas`](fichas/ose_reservas.md) | `catalogo` | 2026-12-17 | `-1` es sin dato (no cero ni número), Canelón Grande y el total metropolitano no existen antes de 2022 y el nombre de… |
| [`parlamento`](fichas/parlamento.md) | `catalogo` | 2026-10-17 | Hay 3 a 4 veces más personas que bancas (los suplentes): un ranking sin un mínimo de citaciones no dice nada. No hay … |
| [`parlamento_comisiones`](fichas/parlamento_comisiones.md) | `url` | 2026-12-13 | A quién recibió una comisión no está en el export: está en el HTML, en texto libre. Una citación anulada sigue en la … |
| [`playas_montevideo`](fichas/playas_montevideo.md) | `catalogo` | 2026-12-18 | Pocitos tiene dos puntos, una celda vacía es no medido, cianobacterias es texto y los enterococos no sirven para cont… |
| [`polen`](fichas/polen.md) | `catalogo` | 2026-12-18 | Una celda vacía no es cero, cada fecha cubre una ventana de 24 a 144 h con huecos de meses, la columna `otras` cambia… |
| [`presupuesto_montevideo`](fichas/presupuesto_montevideo.md) | `url` | 2026-12-18 | Autorizado y recaudado no son equivalentes; incorporado no acredita pago; hay importes negativos. |
| [`residuos_playas_im`](fichas/residuos_playas_im.md) | `catalogo` | 2026-12-18 | Tres (mes, playa) repetidos que no se suman (uno copia el mes anterior), kg estimado por bolsas y 8 de 25 nombres que… |
| [`rupe`](fichas/rupe.md) | `url` | 2026-12-13 | Un dataset por año y un recurso por mes: el vigente es el mes más alto por el nombre, no el último subido. La identif… |
| [`rut`](fichas/rut.md) | `offline` | 2026-10-17 | Excel convierte el RUT en float y se come el cero inicial. |
| [`salto_grande`](fichas/salto_grande.md) | `url` | 2026-10-17 | El arreglo SOAP encoded se llama item: buscar Estacion da lista vacía sin error. |
| [`sanciones`](fichas/sanciones.md) | `catalogo` | 2026-11-27 | El nombre del recurso no es el nombre del archivo y el `rut` viene con relleno. Desde 2026-11, 1.738 de 1.835 RUT vie… |
| [`semanas`](fichas/semanas.md) | `offline` | 2026-10-17 | El 01/01/2027 es la 2026-W53. |
| [`senaclaft_pep`](fichas/senaclaft_pep.md) | `catalogo` | 2026-12-13 | La cédula está en solo dígitos: buscada con puntos y guion devuelve cero filas, que se lee como «no es PEP». |
| [`tanques_im`](fichas/tanques_im.md) | `catalogo` | 2026-12-18 | Un 0 no es tanque vacío (Viera marca 0 en todas sus lecturas), la unidad no está declarada y el semestre pesa 47 MB: … |
| [`ursea`](fichas/ursea.md) | `catalogo` | 2026-10-17 | Se compara sin impuestos contra sin impuestos; el PPI de una ventana rige el mes siguiente; el archivo ex planta de A… |
| [`ursea_sanciones`](fichas/ursea_sanciones.md) | `catalogo` | 2026-12-25 | El archivo dice marzo-2025 pero el recurso se actualiza en el lugar (se elige el único CSV del dataset); dos encabeza… |

[← Inicio](index.md)
