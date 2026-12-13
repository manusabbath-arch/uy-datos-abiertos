# uydatos

[![tests](https://github.com/manusabbath-arch/uy-datos-abiertos/actions/workflows/tests.yml/badge.svg)](https://github.com/manusabbath-arch/uy-datos-abiertos/actions/workflows/tests.yml)
[![PyPI](https://img.shields.io/pypi/v/uydatos)](https://pypi.org/project/uydatos/)
[![Python](https://img.shields.io/pypi/pyversions/uydatos)](https://pypi.org/project/uydatos/)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue)](LICENSE)

> **In English:** strict, dependency-free Python readers for Uruguayan and regional public data
> Central Bank of Uruguay exchange rates, ANCAP fuel prices, INIA weather in Salto, INUMET hourly
> observations from seven national stations, Uruguay River stations, Argentina's CPI, Brazil's
> IPCA, IDE.uy geocoding, RUT/ID check digits). Each reader documents its source's traps and
> **raises instead of silently fixing** bad data.

Lectores **estrictos** de datos públicos de Uruguay y la región, en Python puro (sin
dependencias).

La idea es una sola: **rechazar en vez de arreglar**. Cada fuente de acá tiene al menos una
trampa que no da error y produce una serie creíble pero falsa: una respuesta de error guardada
como si fuera un mes sin datos, columnas con los nombres invertidos, un archivo que apila
publicaciones en vez de ser una serie, una API que sigue sirviendo índices discontinuados. Cada
lector conoce las trampas de su fuente, las documenta y levanta una excepción con el motivo.

| Módulo | Fuente | Qué trae | La trampa principal |
|---|---|---|---|
| `uydatos.bcu` | Banco Central del Uruguay (web service SOAP) | Dólar, Unidad Indexada, peso argentino, real | Una respuesta de error se guarda igual y parece un mes sin cotización. |
| `uydatos.ancap` | ANCAP, catálogo de datos abiertos | Precio máximo al público de combustibles | Las columnas `Unidad` y `Valor` vienen invertidas, y el archivo apila publicaciones. |
| `uydatos.ancap_ventas` | ANCAP, catálogo de datos abiertos | Cantidad de ventas de combustibles por mercado, producto y mes: el denominador de mercado | La columna `Unidad` **mezcla miles de m³ con toneladas**, y el archivo es una ventana móvil de cinco años con huecos en el medio, no sólo al final. |
| `uydatos.inia` | INIA, estación Salto Grande | Lluvia y temperaturas diarias desde 1970, normales y anomalías | El día va de 9:00 a 9:00; un vacío es nulo, no cero. |
| `uydatos.inumet` | INUMET, red nacional | Observaciones horarias de temperatura, lluvia, humedad, viento y presión en siete estaciones del país | La columna `estacion_id` trae el nombre y **puede traer el texto de un error del servidor**; la hora es UTC, no local. |
| `uydatos.ina` | INA (Argentina), sistema de alerta del INFORM (`alerta.ina.gob.ar`) | Nivel y caudal del río Uruguay en las escalas de Prefectura (Salto Grande Arriba/Abajo y Concordia, desde 1931), con fecha de carga | El id es de **serie**, no de estación: por nombre se puede leer la estación 283 «CONCORDIA (DNCPVN-61…)», que es de Brasil. El API no valida el rango (200 con cuerpo vacío) ni declara la unidad; el caudal de Concordia (928) trae 3,5 meses de atraso y la cadena de cache sirve versiones viejas a la primera consulta del día. |
| `uydatos.dinagua` | DINAGUA, Observatorio Hidrológico (`ambiente.gub.uy/dinagua-obh/api`) | Nivel y caudal de 106 estaciones de los ríos del país (Negro, Santa Lucía, Cuareim, Yí, Laguna Merín...) de seis proveedores, y las reservas de OSE; unos 6 días | **Una estación llega partida en trozos de un día que se repiten** (662 series son 106 estaciones; 3 de 803 lecturas repetidas con valor distinto). `-999.0` es sin dato, no un nivel. La altura **no es comparable entre estaciones** (el cero cambia) y ninguna se llama «río Negro»: se buscan por lugar. |
| `uydatos.inumet_avisos` | INUMET, `inumet.gub.uy/tiempo/avisos` | Los avisos meteorológicos vigentes (JSON del sitio, sin histórico) | El texto viene escapado dos veces y `&nbsp;` hace de separador de párrafos; `active` es texto; `due_date` no trae hora. Una lista vacía no prueba calma: es lo que el sitio publica. No se deducen zonas ni colores. |
| `uydatos.diea_tierra` | MGAP-DIEA, serie «Precio de la tierra» (catálogo de datos abiertos) | Compraventas y arrendamientos de campos de 10 o más hectáreas por departamento y semestre, con monto en USD, superficie y contratos | El CSV de compraventas no trae el departamento y parte los decimales; el semestre 999 es sin dato; una fila que falta no es un cero |
| `uydatos.bps_valores` | BPS, valores históricos (`bps.gub.uy`) | El salario mínimo nacional, la BPC, la BFC y la UR mes por mes desde 1992 | Un año sin datos devuelve la tabla actual sin error; el servidor responde gzip sin que se lo pidan; antes de 1993 los valores están en `N$` |
| `uydatos.bps_observatorio` | BPS, Observatorio «BPS en Cifras» (API JSON) | Menú, paneles e indicadores (jubilaciones, pensiones, cotizantes) del tablero | De los 118 bloques de los paneles solo 16 devuelven datos y el resto lista vacía; `pagina` no siempre pagina; los valores de `datos` son heterogéneos y no se convierten |
| `uydatos.dgi_vencimientos` | DGI, calendario general de vencimientos (`gub.uy/direccion-general-impositiva`) | Las fechas de cada obligación del año (CEDE, NO CEDE y por impuesto) con la resolución de cada prórroga | El mes está en la columna y el `data-title` está corrido; el asterisco se reinicia en cada ordinal; sin fecha de actualización |
| `uydatos.dgi_tasas` | DGI, tasas de interés mensuales (`gub.uy/direccion-general-impositiva`) | Mora (Art. 94), facilidades (Art. 33) y reducida, mes a mes del año en curso | La tabla trae el año completo por adelantado; el período sale de la vigencia «01 al 31.01.2026»; el valor es un porcentaje con coma; la historia solo está en los `.ods` |
| `uydatos.impo_valores` | IMPO, `impo.com.uy/valores` | La UR, la URA y el CRA mes por mes desde 1974, con sus decretos | El HTML deja celdas sin cerrar, hay 9 typos de la fuente, antes de 1993 los valores están en `N$` y el CRA no siempre sale del IPC |
| `uydatos.impo_normas` | IMPO, datos abiertos JSON | El texto oficial de una norma por tipo, año y número, con su articulado | Un número inexistente contesta `200` con HTML (no 404), el JSON es `ISO-8859-1` y la búsqueda por texto no existe como JSON: `/bases/search` redirige a Google CSE y `/bases` es HTML |
| `uydatos.inac_hacienda` | INAC, serie mensual de precios de hacienda (XLSX del sitio) | Los precios del novillo, la vaca, la vaquillona y los ovinos en USD por kilo, mes por mes desde 1998 | La columna Fecha no coincide con Año y Mes; el mes viene como `Set` y `set`; «en pie» y «en 4ta balanza» no son comparables |
| `uydatos.inale_leche` | INALE, remisión a planta y composición de la leche (XLS del sitio) | Litros, kilos de sólidos, grasa y proteína de la leche remitida a plantas, mes por mes desde 2002 | La URL cambia cada mes; los sólidos son una cuenta; parte de la serie es estimada y no dice qué meses |
| `uydatos.inia_grilla` | INIA-GRAS, balance hídrico por grilla (catálogo de datos abiertos) | IBH, ANR y PAD por celda de 30 km, por década y mes, desde 2000 | El recurso «ANR 2022» baja el archivo de PAD; el IBH de 2003 viene vacío; el formato cambia entre años; es un modelo y no hay umbrales de sequía |
| `uydatos.ine_icc` | INE, planilla del Índice de Costo de la Construcción de Vivienda (`www5.ine.gub.uy`) | El ICCV general, con participación pública y privado, mes por mes (la serie pública desde 1976), base junio 2023 = 100 | La serie larga no es el índice general; hay una versión oficial y otra recalculada por el laudo; meses de 2017 corregidos |
| `uydatos.ine_ims` | INE, planilla del Índice Medio de Salarios (`www5.ine.gub.uy`) | El IMS nominal mes por mes desde 1968, base julio 2008 = 100 | Es un `.xls` con fechas seriales de Excel; los últimos meses vienen redondeados; no descuenta la inflación |
| `uydatos.ine_ipc` | INE, planilla del IPC (`www5.ine.gub.uy`) | El IPC del total del país mes por mes desde 1937, base octubre 2022 = 100 | Un mes que falta rompe los cocientes y se rechaza; los espejos del catálogo están congelados |
| `uydatos.ine_ech` | INE, planilla de la ECH (`www5.ine.gub.uy`) | La tasa de desempleo por área geográfica (total país, Montevideo, interior y dos tamaños de localidad), mensual, trimestral y anual, desde 2006 | La hoja declara 16.384 columnas y leerla sin acotar pide 1,8 GB; las tres frecuencias están apiladas y el trimestre no se recalcula con los meses redondeados; 22 notas de revisión |
| `uydatos.salto_grande` | Comisión Técnica Mixta de Salto Grande (SOAP) | Estaciones hidrometeorológicas de la cuenca del río Uruguay | El arreglo SOAP encoded se llama `item`: buscar `Estacion` da lista vacía sin error. |
| `uydatos.indec` | API de series de datos.gob.ar | IPC nacional de Argentina, base dic-2016 | La API sigue sirviendo las bases 2003 y 2008, discontinuadas. |
| `uydatos.ibge` | API SIDRA del IBGE | IPCA de Brasil, número-índice | La tabla trae varias variables; una variación leída como índice no da error. |
| `uydatos.compras` | ARCE (OCDS 1.1) | Adjudicaciones del Estado desde 2002: organismo, ítems, cantidad, precio, unidad, moneda, modalidad; precios de referencia por producto | **Un solo ítem es el 77% de lo adjudicado en pesos en 2024** (y otro el 53% en 2025), con cantidad × precio imposible. El total es cantidad × precio; hay llamados y anulaciones mezclados; el ZIP cambia de estructura entre años. **Dos de cada tres adjudicaciones no traen modalidad**, y el mismo producto se declara en unidades distintas (una «caja» de guantes a $0,14). Cinco intendencias no figuran como compradoras en 2025. |
| `uydatos.ursea` | URSEA y ANCAP, catálogo de datos abiertos | Precio de paridad de importación (PPI) de los combustibles, su desglose desde el FOB, y el precio ex planta de ANCAP, comparados mes a mes | Se compara **sin impuestos contra sin impuestos**; el PPI de una ventana rige el mes siguiente; el archivo ex planta de ANCAP es un registro acumulado con tres formatos de fecha y 93 pares contradictorios (todos de gases); una ventana del PPI termina antes de empezar; el recurso «PPI al consumidor final» fue pisado con otro archivo. |
| `uydatos.parlamento` | Parlamento del Uruguay | Asistencias del Senado y Diputados por legislatura (desde 2005), proyectos entrados (desde 1985), leyes promulgadas, **pedidos de informes de Diputados** (uno por uno, con su estado) y la nómina | Hay 3 a 4 veces más personas que bancas (los suplentes): un ranking sin un mínimo de citaciones no dice nada. No hay identificador de persona, así que los homónimos no se pueden separar. Todos los recursos se llaman `csv`. |
| `uydatos.elecciones` | Corte Electoral | Resultados por mesa (totales, votos por partido, plan circuital) de las nacionales 2024, el balotaje 2024 y las departamentales 2025 | Los observados no están en cada mesa: se escrutan en **mesas especiales** sin habilitados ni localidad. Sumar todo da el definitivo; un mapa por localidad nunca cierra con el total. |
| `uydatos.ose` | OSE, su propio CKAN (`datos.ose.com.uy`) | Calidad del agua potable por localidad y trimestre: coliformes, E. coli, pH, turbidez, color y olor, 2017-T1 a 2025-T4 completos | **El separador decimal se parte por localidad**: 35.062 de los 35.070 valores de pH con punto son de Montevideo, y un lector que asuma uno solo pierde el 26% sin dar error. El 93,7% de los valores de color son límites de detección (`<5`), cuatro filas traen el signo al revés (`>0,2`) y el pH llega a **251,0** en una escala de 0 a 14. |
| `uydatos.parlamento_comisiones` | Parlamento, datos abiertos y páginas de comisión | Cuándo se reúne cada comisión y con qué orden del día, qué tiene a estudio, su correo y qué quedó asentado en cada acta | A quién recibió no está en el export: está en el HTML, en texto libre. Una citación anulada sigue en la lista |
| `uydatos.arce_llamados` | ARCE, RSS de compras estatales | Los llamados vigentes con su plazo, el que cierra primero adelante, de todo el Estado o de un inciso | El plazo va escrito dentro de la descripción, con entidades HTML; un inciso inexistente contesta un RSS vacío |
| `uydatos.rupe` | ARCE (RUPE), catálogo de datos abiertos | Si un RUT o una cédula figura en el registro de proveedores, y con qué estado | La identificación va en solo dígitos: con puntos el filtro da cero filas. El vigente es el mes más alto por el nombre del recurso |
| `uydatos.senaclaft_pep` | SENACLAFT, catálogo de datos abiertos | Si una cédula figura en la lista de Personas Expuestas Políticamente, y con qué cargo | Cédula en solo dígitos: con puntos y guion da cero filas, que se lee como «no es PEP» |
| `uydatos.sanciones` | Defensa del Consumidor (SIPC), catálogo de datos abiertos | Sanciones aplicadas a empresas por Defensa del Consumidor | El nombre del recurso no es el nombre del archivo y el `rut` viene con relleno. Desde 2026-11, **1.738 de 1.835 RUT vienen en notación científica** (Excel perdió dígitos): se devuelven como `None`, nunca reconstruidos. |
| `uydatos.limites` | INE, vía la IDE y el MIDES (WFS) | Los 19 departamentos y las 652 localidades, con población y viviendas 2023, y en cuál cae un punto | Hay 20 polígonos de departamentos: uno es el **límite contestado** con Brasil, con el código de Artigas. Sin `srsName=EPSG:4326` la capa llega en metros y ningún punto cae adentro. |
| `uydatos.capas` | DINAGUA, Ambiente, MTOP y PMB (WFS) | Cuencas (5 niveles), áreas protegidas, playas, planos de balnearios, aguas navegables, lagunas y asentamientos irregulares | La capa «balnearios» son **1.110 planos de 206 balnearios** y trae nombres de propietarios, que no se piden. Los asentamientos son una foto de **2014**. |
| `uydatos.censo` | INE, tabulados del Censo 2023 (XLSX) | Población oficial por departamento (cuadro 12) y por localidad (cuadro 13), datos ponderados | La capa cartográfica trae otra cifra para la misma localidad (Salto: 112.527 acá, 114.043 en la capa), y las localidades de un departamento no suman su fila del cuadro 12. |
| `uydatos.ideuy` | IDE.uy (direcciones.ide.uy) | Coordenadas de una dirección o esquina, con su calidad | Ante lo que no encuentra devuelve el centro de la localidad, una puerta vecina u otra calle, sin error. |
| `uydatos.rut` | Offline | Dígito verificador de RUT y cédula | Excel convierte el RUT en float y se come el cero inicial. |
| `uydatos.semanas` | Offline | Semanas ISO 8601 (`W41`) | El 01/01/2027 es la `2026-W53`. |
| `uydatos.feriados` | Offline (leyes en IMPO) | Feriados nacionales (pagos, laborables, trasladados) y días hábiles | El 18/05/2027 es martes: el feriado se observa el lunes 17. «Hábil» tiene dos definiciones y se devuelven las dos. |
| `uydatos.catalogo` | catalogodatos.gub.uy (CKAN) | URLs vigentes de los recursos de un dataset | Las URLs de descarga cambian cuando el organismo resube un archivo. |
| `uydatos.observatorio` | MIDES, Observatorio Social en gub.uy | Los 1.264 indicadores sociales vivos (pobreza, empleo, educación, vivienda...), con su ficha: unidad, fuente y forma de cálculo | **La copia del catálogo quedó en 2019**; la página viva llega a 2024. Dos formatos de número (las páginas viejas usan punto decimal y se rechazan), `-` y `.` son «sin dato», las filas «Total» van mezcladas y los mapas por departamento muestran un solo año. |
| `uydatos.mides` | MIDES, catálogo de datos abiertos | Los 1.869 indicadores de la organización, todos con la misma forma: dimensión libre y `año, valor` al final | El CSV viene en **cp1252**, no en UTF-8: leerlo mal convierte la `ñ` en basura y no falla. |
| `uydatos.hojas` | El archivo que le des (opcional: `openpyxl` y `xlrd`) | Las filas de una hoja de cálculo XLSX o XLS, con los valores ya tipados | El `formato` que declara el catálogo miente: **23 de 24** recursos «XLS» son XLSX. El motor sale de la firma del archivo, no del metadato. |

## Instalación

```sh
pip install uydatos
```

Requiere Python 3.10 o posterior. El paquete base **no tiene dependencias**; leer planillas de
cálculo necesita el extra:

```sh
pip install "uydatos[hojas]"
```

## Uso

Cada módulo separa **bajar** (la única función que sale a internet) de **leer** (que trabaja
sobre el archivo en disco). Así lo bajado queda guardado tal cual vino, y lo que se lee se puede
volver a verificar.

```python
from pathlib import Path
from uydatos import bcu

bcu.descargar(9800, "2025-01", "2026-09", Path("datos/bcu"))   # un XML por mes
ui = bcu.leer_serie(Path("datos/bcu"), 9800)                    # {date: valor}

ui_mensual = {f["mes"]: f["promedio"] for f in bcu.promedio_mensual(ui)}
bcu.a_pesos_de({"2025-01": 1000.0}, base="2026-09", ui=ui_mensual)  # pesos constantes
```

```python
from uydatos.rut import validar_rut, validar_ci

validar_rut(12345678919.0)  # ('dv_ok_estructura_rara', '012345678919'): Excel se había comido el 0
validar_ci("1.234.567-2")    # ('valido', '12345672')
validar_ci("1.234.567-3")    # ('dv_no_valida', '12345673')
```

Desde la línea de comandos:

```sh
python -m uydatos.bcu bajar datos/bcu 2225 2026-01 2026-09
python -m uydatos.bcu serie datos/bcu 2225
python -m uydatos.ancap bajar datos/ancap.csv
python -m uydatos.ancap serie datos/ancap.csv "GASOIL 50-S *"
python -m uydatos.inia bajar datos/inia && python -m uydatos.inia resumen datos/inia
python -m uydatos.dinagua bajar datos/dinagua && python -m uydatos.dinagua resumen datos/dinagua/datos.json "santa lucia"
python -m uydatos.dinagua capturar datos/serie && python -m uydatos.dinagua serie datos/serie "paso de los toros"
python -m uydatos.inumet_avisos bajar datos/avisos.json && python -m uydatos.inumet_avisos ver datos/avisos.json
python -m uydatos.diea_tierra bajar arrendamientos datos/arrendamientos.xlsx && python -m uydatos.diea_tierra resumen arrendamientos datos/arrendamientos.xlsx Soriano
python -m uydatos.bps_valores bajar 21 datos/salario_minimo.html && python -m uydatos.bps_valores ver 21 datos/salario_minimo.html
python -m uydatos.bps_observatorio bajar datos/menu.json menu && python -m uydatos.bps_observatorio leer datos/menu.json
python -m uydatos.dgi_vencimientos bajar datos/vencimientos.html && python -m uydatos.dgi_vencimientos ver datos/vencimientos.html 3
python -m uydatos.dgi_tasas bajar datos/mora.html mora && python -m uydatos.dgi_tasas leer datos/mora.html mora
python -m uydatos.impo_valores bajar datos/valores.html && python -m uydatos.impo_valores ver datos/valores.html 2026
python -m uydatos.impo_normas bajar datos/ley-19850.json leyes 2019 19850 && python -m uydatos.impo_normas leer datos/ley-19850.json
python -m uydatos.inac_hacienda bajar datos/hacienda.xlsx && python -m uydatos.inac_hacienda ver datos/hacienda.xlsx 2026-01 2026-11
python -m uydatos.inale_leche bajar datos/remision.xls && python -m uydatos.inale_leche ver datos/remision.xls 2025-10 2026-10
python -m uydatos.inia_grilla bajar ibh 2025 datos/ibh_2025.csv && python -m uydatos.inia_grilla ver ibh datos/ibh_2025.csv 2025 -34.9 -56.2
python -m uydatos.ine_icc bajar datos/icc.xlsx && python -m uydatos.ine_icc ver datos/icc.xlsx iccv_pu 2025-10 2026-10
python -m uydatos.ine_ims bajar datos/ims.xls && python -m uydatos.ine_ims ver datos/ims.xls 2025-10 2026-10
python -m uydatos.ine_ipc bajar datos/ipc.xlsx && python -m uydatos.ine_ipc ver datos/ipc.xlsx 2025-10 2026-10
python -m uydatos.ine_ech bajar datos/ech0013.xlsx && python -m uydatos.ine_ech ver datos/ech0013.xlsx
python -m uydatos.salto_grande bajar datos/estaciones.xml
python -m uydatos.salto_grande cerca datos/estaciones.xml -31.383 -57.960
python -m uydatos.indec bajar datos/ipc_ar.json
python -m uydatos.ibge bajar datos/ipca.json
python -m uydatos.catalogo inia-precipitacion-temps-extremas-sg
python -m uydatos.inumet bajar precipitacion datos/inumet_precip.csv
python -m uydatos.inumet diaria datos/inumet_precip.csv precip_horario "Salto G3" suma
python -m uydatos.ideuy "Avenida 18 de Julio 1360" --localidad Montevideo --departamento Montevideo
python -m uydatos.ose recursos
python -m uydatos.arce_llamados bajar datos/llamados.xml && python -m uydatos.arce_llamados ver datos/llamados.xml
python -m uydatos.sanciones bajar datos/sanciones.csv
python -m uydatos.sanciones resumen datos/sanciones.csv
```

## Lo que estos lectores se niegan a hacer

- **Rellenar huecos.** Un fin de semana sin cotización devuelve `None`, salvo que se pida
  explícitamente el último día hábil (`hacia_atras=True`), y aun así no salta más de una semana.
- **Convertir un índice en inflación.** Eso es una decisión de análisis, no una lectura.
- **Inventar unidades** que la fuente no declara.
- **Elegir por vos** qué cotización corresponde a un fin fiscal.

## Demos

Tres recorridos completos —un reajuste por IPC, precios de compras y el nivel del río— que muestran
la copia, su sello y un caso de rechazo: ver [`demos/`](demos/README.md).

## Datos personales

`uydatos.sanciones` devuelve `razon_social` y `rut` de personas jurídicas y, en algunos casos, de
personas físicas: el archivo es público y está en el catálogo abierto, pero **qué se versiona y qué
se cruza no lo decide el lector**. El repositorio no publica esos datos.

## Tests

```sh
pip install -e ".[test]"
pytest              # sin red: todo con archivos de prueba
pytest -m red       # contra las fuentes reales
pytest tests/test_trampas.py   # las trampas declaradas, reproducidas sobre archivos armados
```

Y una vez por semana, el lunes:

```sh
python -m uydatos.fuentes estado   # qué fuente del catálogo se movió desde la última medición
python -m uydatos.verificar        # qué fuente dejó de leerse, o cambió de columnas
python -m uydatos.verificar --salida hoy.json --baseline docs/fuentes.json   # qué cambió desde la línea de base
python -m uydatos.verificar --esquema docs/fuentes.json                     # el diccionario, sin red
python -m uydatos.revisiones desde-json datos/   # qué cambió entre el informe anterior y este
```

`estado` pregunta la fecha del recurso que cada lector usa, no la de una URL recordada: `movido`
significa «volver a medir», no «el dato cambió».

## Datos

Este repositorio publica **código**, no datos. Cada fuente tiene sus propias condiciones de uso;
los datos de los catálogos de Uruguay se publican bajo la Licencia de Datos Abiertos de Uruguay.

## Licencia

MIT. Usalo, adaptalo y compartilo; solo mantené el aviso de autoría.
