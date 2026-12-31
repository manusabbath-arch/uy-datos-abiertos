"""uydatos — lectores estrictos de datos públicos de Uruguay y la región.

Cada módulo lee una fuente y **rechaza en vez de arreglar**: una respuesta mala, una columna
cambiada o un hueco en la serie levantan una excepción con el motivo, en lugar de devolver una
serie creíble pero falsa. La única función de cada módulo que sale a internet se llama
`descargar*()`; todo lo demás trabaja sobre archivos en disco.

Módulos:

- `compras`      — compras del Estado (ARCE, OCDS): adjudicaciones, importes por moneda y concentración.
- `elecciones`   — resultados de la Corte Electoral por mesa, con las mesas de observados aparte.
- `bcu`          — cotizaciones del Banco Central del Uruguay (dólar, UI, peso argentino, real).
- `ancap`        — precios máximos de combustibles fijados por el Poder Ejecutivo.
- `ancap_ventas` — cantidad de ventas de combustibles por mercado, producto y mes.
- `ancap_gas` — ventas mensuales de gas natural por zona geográfica (LITORAL y SUR).
- `inia`         — clima diario de cinco estaciones de INIA, con normales y anomalías.
- `salto_grande` — estaciones hidrometeorológicas de la CTM de Salto Grande.
- `miem_electricidad` — generación de electricidad por fuente del Balance Energético Nacional (MIEM), 1965–2025.
- `inumet`       - observaciones meteorológicas horarias de INUMET, en siete estaciones.
- `inumet_avisos` - los avisos meteorológicos vigentes de INUMET (JSON del sitio, sin histórico).
- `bps_valores` - el salario mínimo, la BPC, la BFC y la UR del BPS, mes por mes desde 1992.
- `bps_observatorio` - el tablero «BPS en Cifras»: menú, paneles e indicadores desde su API JSON.
- `diea_tierra` - el precio de la tierra de DIEA (compraventas y arrendamientos por departamento y semestre).
- `diea_anuario_existencias` - existencias de vacunos y ovinos por departamento del Anuario 2026 de DIEA-MGAP.
- `dgi_vencimientos` - el calendario de vencimientos de la DGI (CEDE, NO CEDE y por impuesto) con sus prórrogas.
- `dgi_tasas` - las tasas de interés mensuales de la DGI (mora, facilidades y reducida) del año en curso.
- `impo_valores` - la UR, la URA y el CRA mes por mes desde 1974 (IMPO, con sus typos y su `N$` declarados).
- `parlamento_comisiones` - citaciones, asuntos a estudio y actas de las comisiones del Parlamento.
- `opp_fdi` - la cartera de proyectos del Fondo de Desarrollo del Interior por departamento (tablero de la OPP).
- `arce_llamados` - los llamados vigentes de compras del Estado con su plazo (RSS de ARCE).
- `arce_adjudicaciones` - las adjudicaciones del año en curso, con proveedor, cantidad y unidad (RSS y detalle de ARCE).
- `rupe` - si un RUT o una cédula figura en el registro de proveedores del Estado.
- `senaclaft_pep` - si una cédula figura en la lista PEP de SENACLAFT.
- `impo_normas` - el texto oficial de una norma de IMPO por tipo, año y número (datos abiertos JSON).
- `inac_faena_semanal` - la faena semanal de bovinos y ovinos de INAC, en cabezas, desde 2005.
- `inac_dressing_semanal` - el dressing semanal de INAC por categoría y establecimiento, desde 2013-09.
- `inac_hacienda` - los precios de la hacienda gorda de INAC (novillo, vaca, vaquillona, ovinos) mes por mes desde 1998.
- `inac_imex_semanal` - las exportaciones semanales del sector cárnico de INAC, el denominador del RHE.
- `inac_hacienda_semanal` - precios semanales de la hacienda de INAC (cinco productos), desde 2000.
- `inac_novillo_tipo` - el Valor del Novillo Tipo de INAC en USD por cabeza, 2007-2021.
- `inac_rhe` — la Relación Hacienda/Exportación semanal de INAC (promedio móvil de 3 semanas), desde 2005.
- `inac_novillo_tipo_2` - el Valor del Novillo Tipo 2.0 de INAC en USD por cabeza, desde 2022-01.
- `inale_leche`  - la remisión de leche a plantas de INALE (litros, sólidos, grasa, proteína) mes por mes desde 2002.
- `inale_poder_compra` - el poder de compra de la leche de INALE en pesos y dólares, desde 2014-03.
- `inale_precio_industria` - precio de la industria láctea por leche equivalente, de INALE, desde 2016-01.
- `inia_grilla`  - el balance hídrico de INIA-GRAS (IBH, ANR, PAD) por celda de 30 km, décadas y meses, desde 2000.
- `ine_icc`      - el Índice de Costo de la Construcción de Vivienda del INE (tres series), desde 1976.
- `ine_ims`      - el Índice Medio de Salarios (nominal) del INE mes por mes desde 1968, base julio 2008 = 100.
- `ine_ipc`      - el IPC del INE mes por mes desde 1937 (base octubre 2022 = 100).
- `ine_ippn`     - el IPPN del INE (precios al productor de productos nacionales, CIIU Rev. 4), base octubre 2024 = 100.
- `ine_ech`      - la tasa de desempleo por área geográfica del INE (ECH0013), mensual, trimestral y anual.
- `dinagua`      - nivel y caudal de los ríos del país y reservas de OSE (Observatorio Hidrológico), ~6 días.
- `ina`          — nivel y caudal del río Uruguay (API del INFORM de la INA), con fecha de carga.
- `indec`        — IPC nacional de Argentina (API de series de datos.gob.ar).
- `ibge`         — IPCA de Brasil (API SIDRA del IBGE).
- `ideuy`        — geocodificación de direcciones uruguayas con IDE.uy, directa e inversa.
- `limites`      — departamentos y localidades del INE (con población 2023), y en cuál cae un punto.
- `espacios_culturales` — bibliotecas, museos y teatros de Montevideo, y los más cercanos a un punto.
- `ciclovia` — bicicletas por hora y sentido en un punto de una ciclovía de Montevideo, desde agosto de 2024.
- `anep_egresos` — egresados de educación pública por departamento (ANEP): Primaria, Ciclo Básico y Bachillerato.
- `capas`        — cuencas, áreas protegidas, playas, aguas navegables y asentamientos, en GeoJSON.
- `rut`          — dígito verificador de RUT y cédula uruguaya.
- `semanas`      — semanas ISO 8601 (W1, W2...) con los bordes de año resueltos.
- `catalogo`     — recursos del catálogo de datos abiertos de Uruguay (CKAN).
- `ursea`        — precio de paridad de importación de los combustibles, y su comparación con ANCAP.
- `ursea_sanciones` — sanciones aplicadas por URSEA a empresas reguladas, con fecha, importe y sector.
- `parlamento`   — asistencias de las dos cámaras, proyectos desde 1985 y leyes promulgadas.
- `mides`        — la familia de indicadores de MIDES, todos con la misma forma (copia de 2019).
- `observatorio` — los indicadores del Observatorio Social del MIDES, de su página viva en gub.uy.
- `ose`          — calidad del agua potable de OSE, de su propio CKAN: 36 trimestres de 2017 a 2025.
- `ose_consumo`  — consumo de agua en m3 y conexiones de agua y saneamiento de OSE por departamento y tarifa.
- `playas_montevideo` — agua de las playas de Montevideo desde 2011: enterococos, coliformes y cianobacterias.
- `mtop_omnibus` — horarios de ómnibus interdepartamentales e internacionales de la DNT (MTOP), con filtros.
- `residuos_playas_im` — kg de residuos retirados por mes en cada playa de Montevideo, desde 2023.
- `funcionariado_im` — funcionariado activo de la Intendencia de Montevideo: demografía y vínculos laborales por año.
- `mef_deuda`     — deuda bruta, activos financieros y deuda neta del Gobierno Central (MEF-UGD), trimestre a trimestre.
- `comap`        — proyectos de inversión recomendados por la COMAP (MEF): empresa, RUT, decreto e inversión.
- `lluvia_montevideo` — pluviómetros de la Intendencia de Montevideo: acumulado diario por estación (no oficial).
- `tanques_im` — nivel de los 7 tanques de saneamiento de Montevideo (Intendencia), en streaming.
- `interconsultas_im` — interconsultas del primer nivel de la Intendencia de Montevideo, por policlínica y mes.
- `limnigrafos` — nivel del agua en las dos estaciones de limnígrafos de la Intendencia de Montevideo, desde 2022.
- `aliviaderos` — tres sensores de nivel de los aliviaderos de Punta Carretas (no son descargas), desde 2022.
- `efluentes_im` — muestras de efluentes industriales de Montevideo desde 2013 (Intendencia): 18 mediciones por muestra.
- `ose_reservas` — reservas diarias de OSE del Sistema Metropolitano (Paso Severino y Canelón Grande) desde 2012.
- `ose_metropolitano` — agua del Sistema Metropolitano de OSE: conductividad medida, cloruros y sodio estimados.
- `arroyos_montevideo` — calidad de agua en los arroyos de Montevideo (monitoreo de la Intendencia de Montevideo).
- `censo`       — población del Censo 2023: los tabulados oficiales del INE, por departamento y por localidad.
- `feriados`    — feriados nacionales de Uruguay y días hábiles, calculados sin red a partir de la ley.
- `polen`       — polen y esporas de hongos en el aire de Montevideo (Intendencia y Facultad de Ciencias, Udelar).
- `presupuesto_montevideo` — balance de ejecución de la Intendencia de Montevideo, formato del ejercicio 2025.
- `hojas`        — hojas de cálculo XLSX y XLS, con el motor elegido por la firma del archivo.
- `sanciones`    — sanciones a empresas de Defensa del Consumidor, con su límite de datos personales.
- `camara_granos` — pizarra de granos de la Cámara Mercantil: precio por tonelada en US$, dos veces por semana.
- `camara_raciones` — raciones de la Cámara Mercantil: USD/kg a retirar de planta (aves, cerdos, terneros, lecheras).
- `registro`     — cada lector se declara en su módulo y las tablas se arman solas.
- `fuentes`      — el manifiesto de las fuentes y si alguna se movió desde la última medición.
- `salida`       — una tabla con columnas declaradas, en CSV y JSON: lo que hay detrás de `--formato`.
- `cobertura`    — hasta qué período llegan los datos de una copia, calculado de sus filas.
- `revisiones`   — qué cambió entre dos copias de una fuente, y si el cambio es de dominio.
- `verificar`    — el contrato de forma de las fuentes: filas, columnas y sha256, semana a semana.
- `errores`      — la base común de los rechazos: `DatosInvalidos`, que atrapa a los diecinueve.
"""

__version__ = "0.22.23"

# `Mozilla/5.0 (compatible; nombre/versión; +url)` es la convención de un cliente que no es navegador.
# parlamento.gub.uy (CloudFront) responde 403 a `uydatos/X (…)` y 200 a esta forma (medido el
# 2026-11-27); la identidad no cambia: nombre, versión y repositorio siguen a la vista.
USER_AGENT = f"Mozilla/5.0 (compatible; uydatos/{__version__}; +https://github.com/manusabbath-arch/uy-datos-abiertos)"
