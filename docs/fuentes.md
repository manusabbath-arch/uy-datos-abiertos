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
comap              951 filas  proyecto, tramite, fecha, razon_social, rut, rut_estado, sector, ministerio, decreto, inversion_total_ui, inversion_total_usd, inversion_promovida_usd, actividad
compras         140144 filas  ocid, fecha, fecha_adjudicacion, comprador, proveedor, estado, modalidad, items, importes, sin_moneda
dgi_tasas           12 filas  periodo, tasa
dgi_vencimientos      28 filas  ordinal, titulo
diea_tierra        817 filas  depto, departamento, anio, semestre, monto_usd, hectareas, contratos
dinagua            109 filas  nombre, proveedor
elecciones        7352 filas  opciones, codigo_departamento, departamento, crv, serie, habilitados, emitidos, no_observados, observados, anulados, en_blanco, municipio, tipo
espacios_culturales     249 filas  tipo, gestion, nombre, direccion, telefono, web, correo, informacion, municipio, lat, lon
feriados            --       no lee una fuente: calcula los feriados desde las leyes
hojas               --       necesita un archivo de planilla
ibge               564 filas  periodo, valor
ideuy               --       necesita una dirección
impo_normas          1 filas  numero, titulo, texto, notas, url
impo_valores       628 filas  mes, ur, ur_moneda, ura, ura_moneda, cra_industria_comercio, cra_casa_habitacion, decreto_ur, decreto_ura
ina                 32 filas  id, serie_id, var, unidad, instancia, dia_local, valor, carga, nombre_fuente
inac_hacienda      337 filas  mes
inac_novillo_tipo     180 filas  mes, valor_novillo_tipo, valor_hacienda, valor_agregado_industrial
inale_leche        298 filas  mes, litros, solidos_kg, grasa, proteina
indec              119 filas  periodo, valor
ine_ech             15 filas  zona, zona_etiqueta, frecuencia, puntos, sin_dato
ine_icc            610 filas  fecha, valor
ine_ims            706 filas  fecha, valor
ine_ipc           1073 filas  fecha, valor
ine_ippn          1586 filas  periodo, codigo, indice
inia            101154 filas  fecha, temperaturaMaxima, temperaturaMinima, pluviometro
inia_grilla        179 filas  lon, lat
inumet          402948 filas  fecha, estacion, temp_aire
inumet_avisos       --       una lista vacía es legítima (sin avisos vigentes): `_forma` la rechazaría y el CI se pondría rojo por buen tiempo, un rojo del clima y no de la fuente. La forma la fija `tests/test_inumet_avisos.py`
limites             20 filas  codigo, nombre, departamento, tipo, datos, bbox, poligonos
mides               --       necesita un número de indicador
miem_electricidad      61 filas  anio, fosil_gwh, biomasa_gwh, hidraulica_gwh, eolica_gwh, solar_gwh, total_gwh
mtop_omnibus      8353 filas  empresa, origen, depto_origen, destino, depto_destino, h_salida, h_llegada, recorrido, dias, lugar, depto_lugar, hora, f_inicio, f_fin, id_turno, cod_empresa, cod_linea, cod_origen, cod_destino, cod_lugar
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
aliviaderos          3 filas  fecha, estacion, lon, lat, nivel
arroyos_montevideo    1146 filas  fecha, estacion, arroyo, temperatura, ph, ce, od, dbo, dqo, sst, amonio, fosforo_total, nitrogeno_total, cromo, plomo, coliformes_fecales, nh3, isca, tensoactivos, en_piso
efluentes_im        33 filas  numero_empresa, empresa, fecha, hora, hora_texto, acta, motivo, motivo_clave, tipo_muestra, contramuestra, punto, columna_sin_nombre, ph_in_situ, temperatura_c, ph, dbo5_mg_l, dqo_mg_l, grasas_aceites_mg_l, sulfuros_mg_l, ss1h_ml_l, sst_mg_l, solidos_totales_mg_l, amonio_mg_l, fosforo_mg_l, coliformes_fecales_ufc_100ml, cr_mg_l, pb_mg_l, cd_mg_l, cu_mg_l, zn_mg_l, censura, textos, imposibles, cuenca, vertido, ramo, subramo, padron
limnigrafos          2 filas  fecha, estacion, lon, lat, nivel
lluvia_montevideo      16 filas  estacion_id, estacion, tipo, fecha, lon, lat, acumulado_mm, crudo_mm, estado, observacion
ose_consumo       9044 filas  mes, departamento, tarifa, consumo_m3
ose_reservas      5157 filas  fecha, nivel_ps_m, volumen_ps_m3, nivel_cg_m, volumen_cg_m3, reserva_metropolitana_m3
playas_montevideo   27738 filas  fecha, punto, lugar, playa, coliformes_ufc_100ml, salinidad_psu, temperatura_c, enterococos_ufc_100ml, turbidez_ntu, ph, cianobacterias, cianobacterias_estadio, representativo
polen              508 filas  fecha, reportado, tipo_muestra, nivel, con_dato, sin_dato, ventanas_min, ventana_min, nivel_maximo_de_grupos, nivel_distinto
presupuesto_montevideo   21191 filas  ingresos.ejercicio, ingresos.cuenta, ingresos.descripcion_cuenta, ingresos.balance, ingresos.financiamiento, ingresos.capitulo, ingresos.descripcion_capitulo, ingresos.monto_autorizado, ingresos.monto_recaudado, ingresos.capitulo_corr, ingresos.desc_capitulo_corr, ingresos.capitulo_agrup, ingresos.desc_capitulo_agrup, egresos.ejercicio, egresos.centro_gestor, egresos.descripcion_centro_gestor, egresos.area_funcional, egresos.descripcion_area_funcional, egresos.pos_presupuestaria, egresos.descripcion_pos_presupuestaria, egresos.fondos, egresos.descripcion_fondos, egresos.anio_incorporado, egresos.anio_presupuesto, egresos.codigo_departamento, egresos.descripcion_departamento, egresos.codigo_actividad, egresos.descripcion_actividad, egresos.codigo_derivado, egresos.descripcion_derivado, egresos.tipo_financiamiento, egresos.balance, egresos.clasificacion_egresos, egresos.monto_incorporado, egresos.monto_autorizado
residuos_playas_im    1159 filas  mes, playa, clave, sector, kg
tanques_im           7 filas  fecha, estacion, lon, lat, nivel
arce_adjudicaciones      20 filas  id, procedimiento, organismo, unidad, objeto, publicado, url
opp_fdi             --       el tablero del FDI rechaza con 403 Forbidden los pedidos desde servidores fuera de Uruguay (medido el 15/12/2026; ver PR #75): no se puede verificar desde el CI, hace falta una conexión uruguaya
funcionariado_im    4015 filas  demograficos.sexo, demograficos.rango_etario, demograficos.periodo, demograficos.cant_func, vinculos.cod_dependencia, vinculos.nom_dependencia, vinculos.escalafon, vinculos.reg_contratacion, vinculos.periodo, vinculos.cant_func
ose_metropolitano    1437 filas  fecha, conductividad_medida_4lb, conductividad_medida_5lb, conductividad_medida_6lb, cloruros_estimados_4lb, sodio_estimado_4lb, cloruros_estimados_5lb, sodio_estimado_5lb, cloruros_estimados_6lb, sodio_estimado_6lb
ciclovia          8338 filas  fecha, hora, hacia_ciudad_vieja, hacia_tres_cruces
ute                 --       no baja una fuente: calcula con el pliego y los feriados UTE medidos el 2026-12-31
