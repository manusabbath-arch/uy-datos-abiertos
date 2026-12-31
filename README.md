# uydatos

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/manusabbath-arch/uy-datos-abiertos/main/assets/banner-dark.svg" />
  <img alt="uydatos: lectores estrictos de datos públicos, en Python puro" src="https://raw.githubusercontent.com/manusabbath-arch/uy-datos-abiertos/main/assets/banner-light.svg" width="100%" />
</picture>

[![tests](https://github.com/manusabbath-arch/uy-datos-abiertos/actions/workflows/tests.yml/badge.svg?event=push)](https://github.com/manusabbath-arch/uy-datos-abiertos/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-GitHub%20Pages-1F6FB2)](https://manusabbath-arch.github.io/uy-datos-abiertos/)
[![PyPI](https://img.shields.io/badge/PyPI-uydatos-1F6FB2)](https://pypi.org/project/uydatos/)
[![Python](https://img.shields.io/pypi/pyversions/uydatos)](https://pypi.org/project/uydatos/)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue)](LICENSE)

**85 lectores** · [Módulos](#módulos) · [Docs](https://manusabbath-arch.github.io/uy-datos-abiertos/) · [CLI](docs/cli.md) · [Demos](demos/README.md)

**Español** · [English](https://github.com/manusabbath-arch/uy-datos-abiertos/blob/main/README.en.md)

</div>

> **In English:** strict, dependency-free Python readers for Uruguayan and regional public data
> Central Bank of Uruguay exchange rates, ANCAP fuel prices, INIA daily weather at five stations, INUMET hourly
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

## Por dónde empezar

**Periodismo.** ¿Qué se puede ofertar hoy? `uydatos.arce_llamados`, `uydatos.compras`, `uydatos.arce_adjudicaciones`, `uydatos.parlamento`, `uydatos.sanciones`, `uydatos.elecciones`.

```python
from pathlib import Path
from uydatos import arce_llamados

arce_llamados.descargar(Path("datos/llamados.xml"))
v = arce_llamados.leer(Path("datos/llamados.xml"))
print(len(v), v[0]["cierra"], v[0]["organismo"])
```

**Contabilidad y pymes.** ¿Cuándo es hábil y si el RUT cierra? `uydatos.bcu`, `uydatos.feriados`, `uydatos.rut`, `uydatos.dgi_vencimientos`, `uydatos.bps_valores`, `uydatos.impo_valores`.

```python
from uydatos.feriados import del_anio
from uydatos.rut import validar_ci

print([(f.fecha.isoformat(), f.nombre) for f in del_anio(2027) if f.trasladado])
print(validar_ci("1.234.567-2"))
```

**Investigación.** ¿Qué vale el IPC, sin convertirlo en inflación? `uydatos.ine_ipc` (pide `uydatos[hojas]`), `uydatos.ine_ech`, `uydatos.censo`, `uydatos.limites`, `uydatos.inia`, `uydatos.inumet`, `uydatos.mides`.

```python
from pathlib import Path
from uydatos import ine_ipc

ine_ipc.descargar(Path("datos/ipc.xlsx"))
ipc = ine_ipc.leer(Path("datos/ipc.xlsx"))
print(ipc["indice"]["2026-11"], ipc["base"])
```

**Agentes y asistentes.** Los mismos lectores, como herramientas MCP en [mcp-uruguay](https://github.com/manusabbath-arch/mcp-uruguay). El servidor público (22 herramientas) o las 67 en tu máquina:

```sh
claude mcp add --transport http uruguay https://mcp.cuantocuestauruguay.com/mcp
claude mcp add uruguay -- uvx mcp-uruguay
```

## Módulos

| Módulo | Fuente | Qué trae | La trampa principal |
|---|---|---|---|
| `uydatos.bcu` | Banco Central del Uruguay (web service SOAP) | Dólar, Unidad Indexada, peso argentino, real | Una respuesta de error se guarda igual y parece un mes sin cotización. |
| `uydatos.ancap` | ANCAP, catálogo de datos abiertos | Precio máximo al público de combustibles | Las columnas `Unidad` y `Valor` vienen invertidas, y el archivo apila publicaciones. |
| `uydatos.ancap_ventas` | ANCAP, catálogo de datos abiertos | Cantidad de ventas de combustibles por mercado, producto y mes: el denominador de mercado | La columna `Unidad` **mezcla miles de m³ con toneladas**, y el archivo es una ventana móvil de cinco años con huecos en el medio, no sólo al final. |
| `uydatos.ancap_gas` | ANCAP, catálogo de datos abiertos | Ventas mensuales de gas natural por zona geográfica (LITORAL y SUR) en m³: transporte firme, transporte interrumpible y gas consumido | Dos filas (2023-02 y 2023-03, LITORAL) vienen con 5 campos: falta `TransporteInterrumpible` y el 5.º es `GasConsumido` (se lee como `None`); un `"0"` en `TransporteInterrumpible` es un cero real. |
| `uydatos.inia` | INIA-GRAS, cinco estaciones: Salto Grande (por defecto), Las Brujas, La Estanzuela, Tacuarembó y Treinta y Tres | Lluvia y temperaturas diarias, normales y anomalías; la serie arranca entre 1965 y 1978 según la estación | El día va de 9:00 a 9:00; un vacío es nulo, no cero. Tacuarembó no tiene temperaturas hasta octubre de 1986 |
| `uydatos.inumet` | INUMET, red nacional | Observaciones horarias de temperatura, lluvia, humedad, viento y presión en siete estaciones del país | La columna `estacion_id` trae el nombre y **puede traer el texto de un error del servidor**; la hora es UTC, no local. |
| `uydatos.ina` | INA (Argentina), sistema de alerta del INFORM (`alerta.ina.gob.ar`) | Nivel y caudal del río Uruguay en las escalas de Prefectura (Salto Grande Arriba/Abajo y Concordia, desde 1931), con fecha de carga | El id es de **serie**, no de estación: por nombre se puede leer la estación 283 «CONCORDIA (DNCPVN-61…)», que es de Brasil. El API no valida el rango (200 con cuerpo vacío) ni declara la unidad; el caudal de Concordia (928) trae 3,5 meses de atraso y la cadena de cache sirve versiones viejas a la primera consulta del día. |
| `uydatos.dinagua` | DINAGUA, Observatorio Hidrológico (`ambiente.gub.uy/dinagua-obh/api`) | Nivel y caudal de 106 estaciones de los ríos del país (Negro, Santa Lucía, Cuareim, Yí, Laguna Merín...) de seis proveedores, y las reservas de OSE; unos 6 días | **Una estación llega partida en trozos de un día que se repiten** (662 series son 106 estaciones; 3 de 803 lecturas repetidas con valor distinto). `-999.0` es sin dato, no un nivel. La altura **no es comparable entre estaciones** (el cero cambia) y ninguna se llama «río Negro»: se buscan por lugar. |
| `uydatos.inumet_avisos` | INUMET, `inumet.gub.uy/tiempo/avisos` | Los avisos meteorológicos vigentes (JSON del sitio, sin histórico) | El texto viene escapado dos veces y `&nbsp;` hace de separador de párrafos; `active` es texto; `due_date` no trae hora. Una lista vacía no prueba calma: es lo que el sitio publica. No se deducen zonas ni colores. |
| `uydatos.diea_tierra` | MGAP-DIEA, serie «Precio de la tierra» (catálogo de datos abiertos) | Compraventas y arrendamientos de campos de 10 o más hectáreas por departamento y semestre, con monto en USD, superficie y contratos | El CSV de compraventas no trae el departamento y parte los decimales; el semestre 999 es sin dato; una fila que falta no es un cero |
| `uydatos.diea_anuario_existencias` | MGAP-DIEA, Anuario Estadístico Agropecuario 2026, Cuadro 10 (XLSX del Centro de Descargas) | Existencias de vacunos y ovinos por año agrícola y departamento, en miles de cabezas, al 30 de junio (2018–2025) | El XLSX está formateado para imprimir: título combinado, cabecera con la columna A vacía y dos bloques (vacunos y ovinos) con los departamentos en orden distinto; los totales de 2018 no suman los departamentos por 1; la ficha no declara licencia. [Medición](docs/2026-12-24-diea-anuario-mapa.md) |
| `uydatos.bps_valores` | BPS, valores históricos (`bps.gub.uy`) | El salario mínimo nacional, la BPC, la BFC y la UR mes por mes desde 1992 | Un año sin datos devuelve la tabla actual sin error; el servidor responde gzip sin que se lo pidan; antes de 1993 los valores están en `N$` |
| `uydatos.bps_observatorio` | BPS, Observatorio «BPS en Cifras» (API JSON) | Menú, paneles e indicadores (jubilaciones, pensiones, cotizantes) del tablero | De los 118 bloques de los paneles solo 16 devuelven datos y el resto lista vacía; `pagina` no siempre pagina; los valores de `datos` son heterogéneos y no se convierten |
| `uydatos.dgi_vencimientos` | DGI, calendario general de vencimientos (`gub.uy/direccion-general-impositiva`) | Las fechas de cada obligación del año (CEDE, NO CEDE y por impuesto) con la resolución de cada prórroga | El mes está en la columna y el `data-title` está corrido; el asterisco se reinicia en cada ordinal; sin fecha de actualización |
| `uydatos.dgi_tasas` | DGI, tasas de interés mensuales (`gub.uy/direccion-general-impositiva`) | Mora (Art. 94), facilidades (Art. 33) y reducida, mes a mes del año en curso | La tabla trae el año completo por adelantado; el período sale de la vigencia «01 al 31.01.2026»; el valor es un porcentaje con coma; la historia solo está en los `.ods` |
| `uydatos.impo_valores` | IMPO, `impo.com.uy/valores` | La UR, la URA y el CRA mes por mes desde 1974, con sus decretos | El HTML deja celdas sin cerrar, hay 9 typos de la fuente, antes de 1993 los valores están en `N$` y el CRA no siempre sale del IPC |
| `uydatos.presupuesto_montevideo` | Intendencia de Montevideo, balance 2025 (CKAN) | Ingresos y egresos del ejercicio, con importes decimales y procedencia | Recaudado no es autorizado; en egresos `monto_incorporado` no acredita pago. Hay importes negativos válidos. [Medición](docs/2026-12-18-presupuesto-montevideo.md) |
| `uydatos.impo_normas` | IMPO, datos abiertos JSON | El texto oficial de una norma por tipo, año y número, con su articulado | Un número inexistente contesta `200` con HTML (no 404), el JSON es `ISO-8859-1` y la búsqueda por texto no existe como JSON: `/bases/search` redirige a Google CSE y `/bases` es HTML |
| `uydatos.inac_faena_semanal` | INAC, faena semanal por especie (XLSX del sitio) | Cabezas faenadas por semana en establecimientos habilitados: bovinos (novillos, vacas, vaquillonas, terneros, toros) y ovinos (borregos, capones, carneros, corderos, ovejas), desde 2005 | Cinco filas con fechas incoherentes (una termina el 02/01/2015), cuatro celdas con media cabeza, 32 vacíos en Ovinos y cuatro totales que no suman sus categorías; solo dos hojas, sin porcinos |
| `uydatos.inac_dressing_semanal` | INAC, serie semanal de pesos, rendimiento y dressing (XLSX del sitio) | Peso promedio, rendimiento en 3ra y 4ta, y la brecha de dressing por semana, categoría (novillos, vacas) y establecimiento, desde 2013-09 | La hoja `Grafico` es un pivote truncado solo de Novillos; `Dressing` es `R4/R3 − 1` (negativo), no el porcentaje; `Semana`, `Año`, `Trimestre` y `Mes` no coinciden con la fecha; «TOTAL» y «Total», claves repetidas y rendimientos con valores de peso |
| `uydatos.inac_hacienda` | INAC, serie mensual de precios de hacienda (XLSX del sitio) | Los precios del novillo, la vaca, la vaquillona y los ovinos en USD por kilo, mes por mes desde 1998 | La columna Fecha no coincide con Año y Mes; el mes viene como `Set` y `set`; «en pie» y «en 4ta balanza» no son comparables |
| `uydatos.inac_imex_semanal` | INAC, evolución semanal de exportaciones del sector cárnico (XLSX del sitio) | Exportaciones semanales de carne bovina, ovina y otros productos en millones de USD, miles de toneladas peso carcasa y USD/tonelada, desde 2002; es el denominador del RHE | Dos cabeceras y tres columnas vacías bajo OTROS PRODUCTOS; «Ton PC» está en miles de toneladas; la fecha de actualización de la hoja (16/12) es anterior a la última semana (19/12); 3 filas sin ovina son `None` | [Medición](docs/2026-12-24-inac-imex-semanal.md) |
| `uydatos.inac_hacienda_semanal` | INAC, serie semanal de precios de hacienda (XLSX del sitio) | Los precios semanales del novillo, la vaca, la vaquillona, el cordero y la oveja en USD por kilo, desde 2000; «en pie», «en predressing», «en 4ta balanza» y «en gancho» | Cinco hojas con tres layouts y hasta 16.384 columnas declaradas; una fecha en texto (`31/02/2021`) en novillo se saltea y se cuenta; `Sem_Fin` no siempre son seis días; «en pie» y «en 4ta balanza» no son comparables. [Medición](docs/2026-12-24-inac-hacienda-semanal.md) |
| `uydatos.inac_novillo_tipo` | INAC, serie mensual del Novillo Tipo 2007-2021 (XLS del sitio) | El Valor Novillo Tipo, el valor de la hacienda y el valor agregado industrial en USD por cabeza, mes por mes de 2007 a 2021 | Es un `.xls` con fechas seriales de Excel; el total no siempre suma las dos partes (±1 USD en 22 de 180 meses) y la serie termina en 2021 |
| `uydatos.inac_rhe` | INAC, Relación Hacienda/Exportación semanal (XLSX del sitio) | El RHE de novillo y vaca (promedio móvil de 3 semanas de hacienda en 4ta balanza sobre el ingreso de exportación, en USD/kg canal), semana a semana desde 2005 | La URL fechada `serie-rhe-DD-MM-AAAA.xlsx` cambia cada semana y la fecha del nombre es el fin de semana; dos filas de cabecera con celdas combinadas; no es el ACG spot ni el `inac_hacienda` mensual; los términos de INAC restringen distribuirlo, queda de uso local |
| `uydatos.inac_novillo_tipo_2` | INAC, serie mensual del Novillo Tipo 2.0 (XLS del sitio) | El Valor Novillo Tipo 2.0, el valor de la hacienda y el valor agregado industrial en USD por cabeza, mes por mes desde 2022-01 | Es un `.xls` con fechas seriales de Excel y cabecera de ocho filas; en 3 de 58 meses el total no cierra al centavo con las dos partes; el XLS llega a 2026-10 y el PDF a 2026-11; los términos de INAC restringen redistribuir, así que se lee en local. [Medición](docs/2026-12-24-inac-novillo-tipo-2.md) |
| `uydatos.inale_leche` | INALE, remisión a planta y composición de la leche (XLS del sitio) | Litros, kilos de sólidos, grasa y proteína de la leche remitida a plantas, mes por mes desde 2002 | La URL cambia cada mes; los sólidos son una cuenta; parte de la serie es estimada y no dice qué meses |
| `uydatos.inale_poder_compra` | INALE, índice de poder de compra de la leche (XLSX del sitio) | El poder de compra de la leche en pesos y en dólares, con base marzo 2014 y marzo 2024, mes por mes desde 2014-03 | La URL cambia con el año y el mes de subida; dos bloques lado a lado (pesos y dólares) con cabecera idéntica y dos bases, casi iguales pero distintos en 10 meses; la cabecera está en la fila 11 |
| `uydatos.inale_precio_industria` | INALE, precio de venta de la industria por leche equivalente (XLSX del sitio) | Precio por litro de leche equivalente (promedio, mercado interno y exportación) en US$ y en pesos, con el tipo de cambio, mes por mes desde 2016-01 | La página «precio en tambo» lo enlazó por error, con un mes más que la de la industria; la cabecera está en la fila 13 y la fecha en la columna B; el precio en $ no siempre es US$ × tipo de cambio |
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
| `uydatos.ursea_sanciones` | URSEA, catálogo de datos abiertos | Sanciones aplicadas por URSEA a empresas reguladas de combustibles, electricidad, generadores de vapor, eficiencia energética y agua y saneamiento | El recurso CSV dice `marzo-2025` pero se actualiza en el lugar y comparte nombre con el XLSX y el XML; dos encabezados traen espacio final, 4 fechas vienen ilegibles (`None` con el crudo aparte), `Moneda` mezcla `Unidades Idexadas`, `-` y vacíos, y `Sector` alterna `Electricidad` y `Combustibles Líquidos`. |
| `uydatos.parlamento` | Parlamento del Uruguay | Asistencias del Senado y Diputados por legislatura (desde 2005), proyectos entrados (desde 1985), leyes promulgadas, **pedidos de informes de Diputados** (uno por uno, con su estado) y la nómina | Hay 3 a 4 veces más personas que bancas (los suplentes): un ranking sin un mínimo de citaciones no dice nada. No hay identificador de persona, así que los homónimos no se pueden separar. Todos los recursos se llaman `csv`. |
| `uydatos.elecciones` | Corte Electoral | Resultados por mesa (totales, votos por partido, plan circuital) de las nacionales 2024, el balotaje 2024 y las departamentales 2025, y las Elecciones BPS 2026 por orden y hoja | Los observados no están en cada mesa: se escrutan en **mesas especiales** sin habilitados ni localidad. Sumar todo da el definitivo; un mapa por localidad nunca cierra con el total. |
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
| `uydatos.aliviaderos` | Intendencia de Montevideo | Sensores de nivel de los aliviaderos de Punta Carretas, Montevideo | No son descargas sino tres sensores de nivel; la marea dejó de reportar en 2026, hay instantes con dos valores distintos y la URL de la vista de 24 h está mal escrita en el catálogo (devuelve JSON). |
| `uydatos.arce_adjudicaciones` | ARCE, RSS y página de detalle | Adjudicaciones de compras del Estado del año en curso | El RSS corta en 1.000 publicaciones sin avisar (sin inciso son cuatro días); el monto puede ser una tarifa (1,00 HORA) y no el contrato; un proveedor extranjero no trae RUT. |
| `uydatos.arroyos_montevideo` | Intendencia de Montevideo, monitoreo | Calidad de agua en los arroyos de Montevideo | La fuente no declara unidades, trae 32 de los 65 puntos de la ficha, `nombre_arroyo` es el curso de la cuenca, el ISCA falta en 380 de 1.146 filas y su último dato es de julio de 2026. |
| `uydatos.efluentes_im` | Intendencia de Montevideo, SECCA | Monitoreo de efluentes industriales de Montevideo | Un número es a veces el límite de detección y un 0 en un metal es «no detectable» (lo dice el metadato), el esquema cambió 12 veces y hay archivos en cp1252, en UTF-8 y con texto roto en la fuente. |
| `uydatos.espacios_culturales` | Intendencia de Montevideo | Bibliotecas, museos, teatros y otros espacios culturales de Montevideo, y los más cercanos a un punto | 183 de las 249 filas son espacios descentralizados: sin filtrar por tipo, lo más cercano casi nunca es una biblioteca o un museo. No trae agenda ni horarios y la fuente no declara licencia. [Medición](docs/2026-12-23-espacios-culturales.md) |
| `uydatos.ciclovia` | Intendencia de Montevideo | Bicicletas por hora y por sentido en una ciclovía de Montevideo, desde agosto de 2024 | Es **un solo punto** de conteo. Un día sin filas no es un día sin bicicletas (51 en 2025), y 217 horas de día en cero parecen cortes de la cámara. |
| `uydatos.limnigrafos` | Intendencia de Montevideo | Nivel de agua de dos estaciones, medido por limnígrafos | El cero de cada estación es un piso (el de Ejido y La Paz cambió en 2025), hay años enteros con una línea plana y huecos de semanas; la unidad no está declarada. |
| `uydatos.lluvia_montevideo` | Intendencia de Montevideo, Red Meteorológica de Montevideo | Red de pluviómetros de la Intendencia de Montevideo | El valor es un acumulado diario que se reinicia a las 00:00 (no se suma), la unidad no está declarada y los años 2019 a 2023 son .rar. |
| `uydatos.opp_fdi` | OPP, tablero de ejecución del FDI | Cartera de proyectos del Fondo de Desarrollo del Interior (FDI) por departamento | Un departamento o año sin datos devuelve una página válida con todo en 0; un mes que no terminó viene en 0 y no vacío; el financiamiento OPP no es el costo de la obra. |
| `uydatos.ose_consumo` | OSE | Consumo de agua y conexiones de agua y saneamiento por departamento y tarifa | Siete consumos negativos y dos ceros; las conexiones traen una quinta tarifa «Otros»; saneamiento no publica Montevideo; faltan combinaciones mes × departamento × tarifa y «fecha_foto» es el día de extracción, no el mes. |
| `uydatos.ose_reservas` | OSE | Reservas de agua diarias del Sistema Metropolitano (Paso Severino y Canelón Grande) | `-1` es sin dato (no cero ni número), Canelón Grande y el total metropolitano no existen antes de 2022 y el nombre del archivo de datos cambió entre el 15 y el 17/12. |
| `uydatos.ose_metropolitano` | OSE | Conductividad medida, y cloruros y sodio estimados, del agua del Sistema Metropolitano, por día desde 2023 | La conductividad se mide; los **cloruros y el sodio se estiman** con ella. Hay sodios negativos publicados, y entre enero y abril de 2026 las estimaciones no salen de la fórmula de la ficha. |
| `uydatos.playas_montevideo` | Intendencia de Montevideo, SECCA | Monitoreo del agua de las playas de Montevideo | Pocitos tiene dos puntos, una celda vacía es no medido, cianobacterias es texto y los enterococos no sirven para contralor: la fuente no publica la habilitación de cada playa. |
| `uydatos.polen` | Intendencia de Montevideo y Facultad de Ciencias, Udelar | Polen y esporas de hongos en el aire de Montevideo | Una celda vacía no es cero, cada fecha cubre una ventana de 24 a 144 h con huecos de meses, la columna `otras` cambia de significado y el nivel de la fila no siempre es el máximo de sus grupos. |
| `uydatos.residuos_playas_im` | Intendencia de Montevideo | Residuos retirados de las playas de Montevideo, en kg por mes | Tres (mes, playa) repetidos que no se suman (uno copia el mes anterior), kg estimado por bolsas y 8 de 25 nombres que no coinciden con el monitoreo de agua. |
| `uydatos.funcionariado_im` | Intendencia de Montevideo (CKAN) | Funcionariado activo por año: demografía por sexo y franja etaria, y vínculos por dependencia, escalafón y régimen | Los totales mensuales de las dos tablas no coinciden (2026-01: 7.977 contra 7.998); el año y la tabla salen del nombre del recurso y una combinación ausente no es un cero. [Medición](docs/2026-12-21-funcionariado-im.md) |
| `uydatos.camara_granos` | Cámara Mercantil de Productos del País, pizarra de cereales y oleaginosas (XLSX del sitio) | Precio por tonelada en US$ de trigo, maíz, sorgo, avena, cebada, girasol, soja, canola y sus derivados, puesto en Montevideo, Nueva Palmira o establecimiento, dos veces por semana | La URL fechada (`AAAA.MM.DD_MIERCOLES.xlsx`) cambia dos veces por semana y la página apila todos los años; el día del nombre miente (2026-02-17 es martes y dice Miércoles); no hay celdas vacías para «sin precio» sino «Nominal», asteriscos de 5 y 6 y rangos `180/190`; un 180190 en U6 no se corrige. [Medición](docs/2026-12-24-camara-granos.md) |
| `uydatos.camara_raciones` | Cámara Mercantil de Productos del País, alimentos balanceados (XLSX del sitio) | Precio por kilo en US$ de 20 raciones (aves, cerdos, terneros, lecheras, carneros, equinos), a retirar de planta | La URL es `AAAA.MM.DD.xlsx` (2025 trae un guion colgando); las celdas son texto `USD 0.492` o coma decimal; `USD 0.000` es cero publicado; `2026-09-25` está duplicada; solo se lee la hoja `ESPAÑOL`; el GET puede devolver WAF HTML. [Medición](docs/2026-12-24-camara-raciones.md) |
| `uydatos.ine_ippn` | INE, planilla del IPPN (`www5.ine.gub.uy`) | El Índice de Precios al Productor de Productos Nacionales mes por mes desde 2024-10, general y 60 códigos CIIU, base octubre 2024 = 100 | Algunos meses vienen como texto (`set-26`) y el secreto estadístico es `(s)`, que no es un cero |
| `uydatos.miem_electricidad` | MIEM, Dirección Nacional de Energía (catálogo) | Generación de electricidad por fuente y por año desde 1965, en GWh: fósil, biomasa, hidráulica, eólica, solar y total | El CSV viene en latin-1 (`AÑO`), y una celda vacía de biomasa, eólica o solar es sin dato, no cero |
| `uydatos.ute` | UTE, pliego tarifario y feriados 2026 (offline) | Bandas horarias (punta, llano, valle) y costo de energía de un CSV horario del portal de UTE, para TRS, TRD y TRT | Los feriados sin punta son los 15 días que publica UTE (incluye los laborables), no los 5 pagos; la punta se elige entre 17–21, 18–22 y 19–23 y el pliego no incluye IVA. [Medición](docs/2026-12-31-ute.md) |
| `uydatos.mtop_omnibus` | MTOP, Dirección Nacional de Transporte (catálogo) | Horarios de ómnibus interdepartamentales e internacionales, parada por parada, con su vigencia | El CSV viene en cp1252, `Id.Turno` no identifica una fila y `Fe` en `Dias` es feriado |
| `uydatos.tanques_im` | Intendencia de Montevideo | Nivel de los tanques de la red de saneamiento de Montevideo | Un 0 no es tanque vacío (Viera marca 0 en todas sus lecturas), la unidad no está declarada y el semestre pesa 47 MB: se lee en streaming. |
| `uydatos.anep_egresos` | ANEP, Observatorio de la Educación (XLSX) | Egresados de educación pública por departamento y año: 6.° de Primaria (2015–2025), Ciclo Básico (2017–2025) y Bachillerato (2018–2025) | Primaria trae decimales de Excel (se redondean sólo si están a 1e-6 de un entero), los años 2020 y 2021 vienen como «2020 (b)» y «2021 (b)», `MONTEVIDEO` está en mayúsculas y los totales se mezclan con los 19 departamentos. [Medición](docs/2026-12-24-anep-egresos.md) |
| `uydatos.mef_deuda` | MEF, Unidad de Gestión de Deuda (sitio de la UGD) | Deuda bruta, activos financieros (liquidez de tesorería y otros activos) y deuda neta del Gobierno Central, por período, en millones de USD, miles de millones de UYU y % del PIB | El nombre del XLSX cambia cada trimestre y se resuelve en la página; las etiquetas están en la columna B con espacios iniciales, hay 207 columnas vacías al final y el último período de `% de PIB` trae ` (*)` preliminar |
| `uydatos.comap` | MEF, COMAP (XLSX del sitio) | Proyectos de inversión que la COMAP recomendó aprobar, uno por fila: empresa, RUT, sector, ministerio, decreto e inversión, desde 2025 | Es la recomendación, no la aprobación ni lo exonerado; un solo proyecto es el 78 % de la inversión de 2025; esa hoja declara 1.048.576 filas y trae 1.207; de 2024 para atrás solo hay PDF. [Medición](docs/2026-12-30-comap.md) |

## Instalación

```sh
pip install uydatos
```

Requiere Python 3.10 o posterior. El paquete base **no tiene dependencias**; leer planillas de
cálculo necesita el extra:

```sh
pip install "uydatos[hojas]"
```

En Windows, si `python` no está en el PATH (el alias de Microsoft Store lo intercepta), usá
`py -3 -m venv .venv` o instalá Python desde <https://www.python.org/downloads/>.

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

Desde la línea de comandos, cada lector trae `bajar` y una orden de lectura o resumen: [la lista completa](docs/cli.md).
Algunas salen en CSV o JSON con `--formato`: [cuáles y cómo](docs/cli.md#csv-y-json).

## Principios

Un lector **rechaza en vez de arreglar**: si el dato no cumple el contrato, levanta con el motivo;
un vacío es nulo y nunca cero; toda cifra se puede citar. Lo que estos lectores se niegan a hacer
—rellenar huecos, convertir un índice en inflación, inventar unidades, elegir por vos— y el resto
de las reglas están en [principios de diseño](docs/principios.md).

## Demos

Cuatro recorridos completos —un reajuste por IPC, precios de compras, el nivel del río y el
separador decimal del agua— que muestran la copia, su sello y un caso de rechazo: ver
[`demos/`](demos/README.md).

## Datos personales

`uydatos.sanciones` devuelve `razon_social` y `rut` de personas jurídicas y, en algunos casos, de
personas físicas: el archivo es público y está en el catálogo abierto, pero **qué se versiona y qué
se cruza no lo decide el lector**. El repositorio no publica esos datos.

## Tests

Sin red, con archivos de prueba: `pytest`. Contra las fuentes reales: `pytest -m red`. Una vez por semana, `uydatos.verificar` avisa qué fuente dejó de leerse o cambió de columnas. [Cómo correrlos y qué mide cada uno](docs/tests.md).

## No es oficial

`uydatos` es un proyecto independiente: **no es de Agesic ni de ningún organismo**, y no habla en nombre de las
fuentes que lee. Si una cifra no coincide con la que publica el organismo, manda la del organismo. Mirá primero la fecha
de tu copia, porque algunas fuentes corrigen datos ya publicados; si con el archivo de hoy la diferencia sigue,
[abrí un issue](https://github.com/manusabbath-arch/uy-datos-abiertos/issues/new/choose).

## Datos

Este repositorio publica **código**, no datos. Cada fuente tiene sus propias condiciones de uso;
los datos de los catálogos de Uruguay se publican bajo la Licencia de Datos Abiertos de Uruguay.

El sitio tiene una excepción declarada: la calculadora de
[ajuste paramétrico](https://manusabbath-arch.github.io/uy-datos-abiertos/ajuste-parametrico/) publica las series
del IPC, el IMS y el ICCV del INE, citadas y con su sha256. Las baja el workflow `docs` al publicar y no se versionan acá: un `mkdocs build` local
no las trae, y la calculadora pide los valores a mano. Para tenerlas en local, corré antes
`python scripts/generar_indices.py`.

## Cómo citar

Si usás `uydatos` en un trabajo, citá el paquete con la información de [`CITATION.cff`](CITATION.cff)
(GitHub lo muestra en **Cite this repository**). Los datos no son del paquete: cada fuente tiene su
proveedor y su licencia, y `uydatos.origen` los lee de la fuente para citar el dato:

```sh
python -m uydatos origen ursea ex_planta
```

Lo medido por lector está en [2026-12-21-licencias-medicion.md](docs/2026-12-21-licencias-medicion.md).

## Contribuir

Hay [una guía](CONTRIBUTING.md) con las reglas del paquete y [una plantilla](docs/plantilla-lector.md)
para escribir un lector nuevo, punto por punto. Los issues y los PR tienen plantillas para reportar
un bug o proponer una fuente. Todas las mediciones, guías y planes están en el
[índice de documentos](docs/README.md).

## Seguridad

Para reportar una vulnerabilidad, [mirá la política](SECURITY.md). Solo la última versión publicada
recibe arreglos.

## Licencia

MIT. Usalo, adaptalo y compartilo; solo mantené el aviso de autoría.
