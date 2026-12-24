# El contrato observado de las fuentes (informe del 2026-12-14)
ancap            26618 filas  anio, mes, producto, precio, unidad
ancap_ventas      1223 filas  mercado, anio, mes, familia, linea, bandera, cantidad, unidad
anep_egresos       588 filas  nivel, anio, departamento, es_total, egresados, nota_anio
arce_llamados      634 filas  id, titulo, organismo, unidad, objeto, cierra, publicado, modificado, url
bcu                 30 filas  fecha, valor
bps_observatorio      91 filas  id, padre, orden, nombre
bps_valores         59 filas  vigencia, valor, moneda
capas              237 filas  codigo, nombre, departamento, datos, bbox, punto
catalogo            --       no es una fuente: se mide con `python -m uydatos.catalogo --faltantes`
censo              660 filas  codigo, departamento, localidad, poblacion
compras         140144 filas  ocid, fecha, fecha_adjudicacion, comprador, proveedor, estado, modalidad, items, importes, sin_moneda
dgi_tasas           12 filas  periodo, tasa
dgi_vencimientos      28 filas  ordinal, titulo
diea_tierra        817 filas  depto, departamento, anio, semestre, monto_usd, hectareas, contratos
dinagua            109 filas  nombre, proveedor
elecciones        7352 filas  opciones, codigo_departamento, departamento, crv, serie, habilitados, emitidos, no_observados, observados, anulados, en_blanco, municipio, tipo
feriados            --       no lee una fuente: calcula los feriados desde las leyes
hojas               --       necesita un archivo de planilla
ibge               564 filas  periodo, valor
ideuy               --       necesita una dirección
impo_normas          1 filas  numero, titulo, texto, notas, url
impo_valores       628 filas  mes, ur, ur_moneda, ura, ura_moneda, cra_industria_comercio, cra_casa_habitacion, decreto_ur, decreto_ura
ina                 32 filas  id, serie_id, var, unidad, instancia, dia_local, valor, carga, nombre_fuente
inac_hacienda      337 filas  mes
inale_leche        298 filas  mes, litros, solidos_kg, grasa, proteina
indec              119 filas  periodo, valor
ine_ech             15 filas  zona, zona_etiqueta, frecuencia, puntos, sin_dato
ine_icc            610 filas  fecha, valor
ine_ims            706 filas  fecha, valor
ine_ipc           1073 filas  fecha, valor
inia             20607 filas  fecha, temperaturaMaxima, temperaturaMinima, pluviometro
inia_grilla        179 filas  lon, lat
inumet          402948 filas  fecha, estacion, temp_aire
inumet_avisos       --       una lista vacía es legítima (sin avisos vigentes): `_forma` la rechazaría y el CI se pondría rojo por buen tiempo, un rojo del clima y no de la fuente. La forma la fija `tests/test_inumet_avisos.py`
limites             20 filas  codigo, nombre, departamento, tipo, datos, bbox, poligonos
mides               --       necesita un número de indicador
observatorio        --       necesita un slug de indicador
ose                 --       son 122 MB y el dataset se actualiza una vez al año: la señal de cambio sale gratis de `ose.recursos_vigentes()` (tamaño y last_modified que declara CKAN) y de `ose.hace_falta_bajar()`; la forma la fija el test `red` de `test_ose.py`
parlamento         569 filas  fecha, asunto, carpetas, titulo, tipo
parlamento_comisiones      10 filas  fecha, acta, version_taquigrafica, asuntos, entrados, temas
rupe            118749 filas  _id, pais_prov, identificacion_prov, denominacion_social_prov, domicilio_fiscal, localidad_prov, departamento_prov, estado_prov
rut                 --       no lee una fuente: calcula el dígito verificador
salto_grande        --       necesita una estación y una variable
sanciones         1835 filas  razon_social, nombre_comercial, rut, rut_crudo, departamento, fecha, motivo, tipo, monto_ur
semanas             --       no lee una fuente: cuenta semanas ISO
senaclaft_pep     5595 filas  _id, CI, NOMBRE, CARGO, ORGANISMO
ursea              590 filas  inicio, fin, vigencia, dias, producto, sin_impuestos, sin_impuestos_con_agro, con_impuestos
