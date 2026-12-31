# Línea de comandos

Cada lector trae su `python -m uydatos.<modulo>` con `bajar` y una orden de lectura o resumen. Los archivos que genera `bajar` son los mismos que lee Python: sirven para revisar la copia al día siguiente. `python -m uydatos` (sin módulo) lista todos los subcomandos; el que no figura ahí es sólo biblioteca.

Desde la línea de comandos:

```sh
python -m uydatos.bcu bajar datos/bcu 2225 2026-01 2026-09
python -m uydatos.bcu serie datos/bcu 2225
python -m uydatos.ancap bajar datos/ancap.csv
python -m uydatos.ancap serie datos/ancap.csv "GASOIL 50-S *"
python -m uydatos.inia bajar datos/inia && python -m uydatos.inia resumen datos/inia
python -m uydatos.inia bajar datos/inia --estacion lb && python -m uydatos.inia resumen datos/inia --estacion lb
python -m uydatos.dinagua bajar datos/dinagua && python -m uydatos.dinagua resumen datos/dinagua/datos.json "santa lucia"
python -m uydatos.dinagua capturar datos/serie && python -m uydatos.dinagua serie datos/serie "paso de los toros"
python -m uydatos.inumet_avisos bajar datos/avisos.json && python -m uydatos.inumet_avisos ver datos/avisos.json
python -m uydatos.diea_tierra bajar arrendamientos datos/arrendamientos.xlsx && python -m uydatos.diea_tierra resumen arrendamientos datos/arrendamientos.xlsx Soriano
python -m uydatos.diea_anuario_existencias bajar datos/existencias.xlsx && python -m uydatos.diea_anuario_existencias ver datos/existencias.xlsx 2025 Tacuarembó
python -m uydatos.bps_valores bajar 21 datos/salario_minimo.html && python -m uydatos.bps_valores ver 21 datos/salario_minimo.html
python -m uydatos.bps_observatorio bajar datos/menu.json menu && python -m uydatos.bps_observatorio leer datos/menu.json
python -m uydatos.dgi_vencimientos bajar datos/vencimientos.html && python -m uydatos.dgi_vencimientos ver datos/vencimientos.html 3
python -m uydatos.dgi_tasas bajar datos/mora.html mora && python -m uydatos.dgi_tasas leer datos/mora.html mora
python -m uydatos.impo_valores bajar datos/valores.html && python -m uydatos.impo_valores ver datos/valores.html 2026
python -m uydatos.impo_normas bajar datos/ley-19850.json leyes 2019 19850 && python -m uydatos.impo_normas leer datos/ley-19850.json
python -m uydatos.inac_faena_semanal bajar datos/faena_semanal.xlsx && python -m uydatos.inac_faena_semanal ver datos/faena_semanal.xlsx 2026-12-06 2026-12-19
python -m uydatos.inac_dressing_semanal bajar datos/dressing.xlsx && python -m uydatos.inac_dressing_semanal ver datos/dressing.xlsx 2026-10-31 2026-12-05
python -m uydatos.inac_hacienda bajar datos/hacienda.xlsx && python -m uydatos.inac_hacienda ver datos/hacienda.xlsx 2026-01 2026-11
python -m uydatos.inac_imex_semanal bajar datos/imex.xlsx && python -m uydatos.inac_imex_semanal ver datos/imex.xlsx 2026-11-01 2026-12-31
python -m uydatos.inac_hacienda_semanal bajar datos/hacienda_semanal.xlsx && python -m uydatos.inac_hacienda_semanal ver datos/hacienda_semanal.xlsx 2026-11-01 2026-12-13
python -m uydatos.inac_novillo_tipo bajar datos/novillo_tipo.xls && python -m uydatos.inac_novillo_tipo ver datos/novillo_tipo.xls 2007-01 2021-12
python -m uydatos.inac_rhe bajar datos/rhe.xlsx && python -m uydatos.inac_rhe ver datos/rhe.xlsx 2026-11-01 2026-12-12
python -m uydatos.inac_novillo_tipo_2 bajar datos/novillo_tipo_2.xls && python -m uydatos.inac_novillo_tipo_2 ver datos/novillo_tipo_2.xls 2022-01 2026-10
python -m uydatos.inale_leche bajar datos/remision.xls && python -m uydatos.inale_leche ver datos/remision.xls 2025-10 2026-10
python -m uydatos.camara_granos bajar datos/granos.xlsx && python -m uydatos.camara_granos ver datos/granos.xlsx 2026-12-23
python -m uydatos.camara_raciones bajar datos/raciones.xlsx && python -m uydatos.camara_raciones ver datos/raciones.xlsx 2026-12-18
python -m uydatos.inale_poder_compra bajar datos/poder_compra.xlsx && python -m uydatos.inale_poder_compra ver datos/poder_compra.xlsx 2026-01 2026-11
python -m uydatos.inale_precio_industria bajar datos/precio_industria.xlsx && python -m uydatos.inale_precio_industria ver datos/precio_industria.xlsx 2026-01 2026-10
python -m uydatos.inia_grilla bajar ibh 2025 datos/ibh_2025.csv && python -m uydatos.inia_grilla ver ibh datos/ibh_2025.csv 2025 -34.9 -56.2
python -m uydatos.ine_icc bajar datos/icc.xlsx && python -m uydatos.ine_icc ver datos/icc.xlsx iccv_pu 2025-10 2026-10
python -m uydatos.ine_ims bajar datos/ims.xls && python -m uydatos.ine_ims ver datos/ims.xls 2025-10 2026-10
python -m uydatos.ine_ipc bajar datos/ipc.xlsx && python -m uydatos.ine_ipc ver datos/ipc.xlsx 2025-10 2026-10
python -m uydatos.ine_ippn bajar datos/ippn.xlsx && python -m uydatos.ine_ippn ver datos/ippn.xlsx 01 2025-10 2026-10
python -m uydatos.ine_ech bajar datos/ech0013.xlsx && python -m uydatos.ine_ech ver datos/ech0013.xlsx
python -m uydatos.salto_grande bajar datos/estaciones.xml
python -m uydatos.salto_grande cerca datos/estaciones.xml -31.383 -57.960
python -m uydatos.miem_electricidad bajar datos/miem && python -m uydatos.miem_electricidad resumen datos/miem/miem_electricidad.csv 2020 2025
python -m uydatos.mef_deuda bajar datos/deuda.xlsx && python -m uydatos.mef_deuda resumen datos/deuda.xlsx
python -m uydatos.comap bajar datos/comap.xlsx --anio 2025 && python -m uydatos.comap resumen datos/comap.xlsx
python -m uydatos.indec bajar datos/ipc_ar.json
python -m uydatos.ibge bajar datos/ipca.json
python -m uydatos.catalogo inia-precipitacion-temps-extremas-sg
python -m uydatos.inumet bajar precipitacion datos/inumet_precip.csv
python -m uydatos.inumet diaria datos/inumet_precip.csv precip_horario "Salto G3" suma
python -m uydatos.ideuy "Avenida 18 de Julio 1360" --localidad Montevideo --departamento Montevideo
python -m uydatos.ose recursos
python -m uydatos.ose_consumo bajar datos/ose_consumo && python -m uydatos.ose_consumo resumen datos/ose_consumo/consumos_m3_departamento.csv
python -m uydatos.ose_reservas bajar datos/ose_reservas && python -m uydatos.ose_reservas resumen datos/ose_reservas/datos.csv
python -m uydatos.ose_metropolitano bajar datos/ose_metropolitano.csv && python -m uydatos.ose_metropolitano ultimo datos/ose_metropolitano.csv
python -m uydatos.playas_montevideo bajar datos/playas && python -m uydatos.playas_montevideo ultimo datos/playas/datos.csv
python -m uydatos.mtop_omnibus bajar datos/mtop_omnibus && python -m uydatos.mtop_omnibus filas datos/mtop_omnibus/horarios_largadistancia_dnt.csv --empresa COPSA --dia Fe
python -m uydatos.residuos_playas_im bajar datos/residuos && python -m uydatos.residuos_playas_im resumen datos/residuos/datos.csv
python -m uydatos.funcionariado_im bajar datos/funcionariado 2026 && python -m uydatos.funcionariado_im resumen datos/funcionariado/demograficos_2026.csv demograficos
python -m uydatos.lluvia_montevideo bajar datos/lluvia && python -m uydatos.lluvia_montevideo ahora datos/lluvia/ultimas_24h.csv
python -m uydatos.tanques_im bajar datos/tanques && python -m uydatos.tanques_im ultimo datos/tanques/ultimas_24h.csv
python -m uydatos.limnigrafos bajar datos/limnigrafos && python -m uydatos.limnigrafos cambio datos/limnigrafos/ultimas_24h.csv 4
python -m uydatos.aliviaderos bajar datos/aliviaderos && python -m uydatos.aliviaderos resumen datos/aliviaderos/ultimas_24h.csv
python -m uydatos.efluentes_im bajar datos/efluentes 2026-01 2026-11 && python -m uydatos.efluentes_im resumen datos/efluentes/efluentes_2026-11.csv
python -m uydatos.espacios_culturales bajar datos/espacios.csv && python -m uydatos.espacios_culturales cerca datos/espacios.csv -34.9 -56.17 --tipo Biblioteca
python -m uydatos.ciclovia bajar datos/ciclovia.csv && python -m uydatos.ciclovia dias datos/ciclovia.csv --formato csv
python -m uydatos.interconsultas_im bajar datos/interconsultas && python -m uydatos.interconsultas_im resumen datos/interconsultas/interconsultas_2026.csv
python -m uydatos.anep_egresos bajar datos/anep_egresos && python -m uydatos.anep_egresos resumen datos/anep_egresos --totales
python -m uydatos.arce_llamados bajar datos/llamados.xml && python -m uydatos.arce_llamados ver datos/llamados.xml
python -m uydatos.sanciones bajar datos/sanciones.csv
python -m uydatos.sanciones resumen datos/sanciones.csv
python -m uydatos.ursea_sanciones bajar datos/ursea_sanciones.csv
python -m uydatos.ursea_sanciones resumen datos/ursea_sanciones.csv
python -m uydatos.ancap_gas bajar datos/ancap_gas.csv
python -m uydatos.ancap_gas resumen datos/ancap_gas.csv
```

## CSV y JSON

Algunas órdenes aceptan `--formato csv` o `--formato json`. Sin la opción sale el texto de siempre.

```sh
python -m uydatos.bcu serie datos/bcu 2225 --formato csv > dolar.csv
python -m uydatos.ine_ipc ver datos/ipc.xlsx 2025-10 2026-10 --formato json > ipc.json
python -m uydatos.inumet diaria datos/inumet_precip.csv precip_horario "Salto G3" suma --formato csv --sello sello.json > lluvia.csv
python -m uydatos.inumet resumen datos/inumet_precip.csv precipitacion --formato csv
python -m uydatos.compras bajar 2025 datos/compras2025.zip && python -m uydatos.compras resumen datos/compras2025.zip --formato csv
python -m uydatos.feriados anio 2027 --formato csv
```

- **Series:** siempre las mismas tres columnas, `fecha`, `serie` y `valor`. Una serie mensual lleva `AAAA-MM`, sin día.
  `bcu serie` trae dos: el promedio y los días que lo forman. `ine_ipc ver` trae todos los meses del rango.
- **CSV:** coma, UTF-8, un encabezado y ninguna línea de comentario. Un dato que falta es una celda vacía, nunca cero.
- **JSON:** `{"columnas": [{"nombre", "tipo"}], "filas": [...], "sello": {...}}`.
- **Procedencia:** en JSON va en `sello`. En CSV, `--sello ARCHIVO` la escribe aparte. `bcu` todavía no tiene sello: sale
  `null` y lo avisa.
- **Hasta qué período llega:** `bcu serie` e `ine_ipc ver` agregan `cobertura` al JSON, calculada sobre todo lo leído y no
  sobre lo pedido. Los campos y los lectores que la calculan están en [cobertura.md](cobertura.md).
- **En `compras resumen`** hay una fila por comprador y moneda: `adjudicaciones` se repite, no la sumes entre filas.

```python
import pandas as pd

dolar = pd.read_csv("dolar.csv").pivot(index="fecha", columns="serie", values="valor")
```

## El balance de Montevideo

Para el balance de Montevideo, `verificar` guarda cada copia oficial en un subdirectorio nuevo. `resumen` lee una copia sin red ni suma importes:

```sh
python -m uydatos.verificar presupuesto_montevideo --destino datos/presupuesto
for copia in datos/presupuesto/presupuesto_montevideo-*/balancepresupuesto2025.zip; do
    python -m uydatos presupuesto_montevideo resumen "$copia"
done
```

## Citar la fuente: `origen`

La Licencia de Datos Abiertos de Uruguay pide citar al proveedor y la licencia junto al dato. `origen` los
lee de la fuente, en el momento, para los lectores que saben hacerlo:

```sh
python -m uydatos origen                      # la lista, con los argumentos de cada uno
python -m uydatos origen ursea ex_planta      # ANCAP · licencia odc-uy · https://...
python -m uydatos origen limites localidades  # MIDES · la fuente no declara licencia
python -m uydatos origen catalogo inia-precipitacion-temps-extremas-sg
```

«La fuente no declara licencia» es eso: no se supone ninguna. Los lectores que no están en la lista no leen
su licencia de la fuente; lo medido para cada uno está en
[2026-12-21-licencias-medicion.md](2026-12-21-licencias-medicion.md). Sale con 2 si el lector no existe, no
lee su licencia o los argumentos no sirven, y con 1 si la fuente no respondió.

## Más lectores

Las órdenes de los lectores que no están arriba, verificadas contra el `argparse` de cada módulo (y copiadas de su docstring cuando trae ejemplos):

```sh
python -m uydatos.ancap_ventas resumen datos/ancap_ventas.csv
python -m uydatos.arce_adjudicaciones ver datos/arce_adjudicaciones.json
python -m uydatos.arroyos_montevideo ultimo datos/arroyos/arroyos_montevideo.csv
python -m uydatos.capas bajar playas datos/capas
python -m uydatos.censo bajar departamentos datos/censo
python -m uydatos.compras bajar 2025 datos/compras
python -m uydatos.elecciones bajar balotaje-2024 totales datos/balotaje.csv
python -m uydatos.elecciones bajar bps-2026 pasivos datos/bps_pasivos.csv && python -m uydatos.elecciones bps datos/bps_pasivos.csv pasivos --departamento Salto
python -m uydatos.hojas ver datos/hoja.xlsx
python -m uydatos.ina resumen datos/ina
python -m uydatos.limites bajar departamentos datos/limites
python -m uydatos.mides listar
python -m uydatos.observatorio buscar pobreza
python -m uydatos.opp_fdi bajar datos/opp/fdi.html
python -m uydatos.parlamento bajar proyectos datos/parlamento
python -m uydatos.parlamento_comisiones agenda diputados 2026-01-01 2026-01-31
python -m uydatos.polen ultimos datos/polen/polen_2026.csv 7
python -m uydatos.presupuesto_montevideo resumen datos/presupuesto/balancepresupuesto2025.zip
python -m uydatos.rupe 12345678
python -m uydatos.senaclaft_pep 12345678
python -m uydatos.ursea comparar datos/ "Gasoil 50-S"
```

[← Volver al README](../README.md)
