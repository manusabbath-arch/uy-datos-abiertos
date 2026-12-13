# Corpus dorado semántico del INE (WU-07)

Medido el 2026-12-13 para decidir si el catálogo genérico de WU-08 se justifica. Cada valor esperado
se leyó de la celda del archivo oficial, no de la salida de un lector: medir contra el propio parser
sería circular. Los archivos se descargaron del sitio del INE y se guardaron con su `sha256`; las
planillas que ya son fixture del paquete se citan por su nombre.

Las anclas se muestran redondeadas (seis decimales o menos) para no dejar corridas de dígitos que parezcan documentos personales; los valores exactos están en las fixtures y en los tests de cada lector.

## Resumen

| # | Planilla | Cobertura | Series (según el parser del vecino) | Lector | Resultado |
|---|---|---|---|---|---|
| 1 | IPC general (`IPC gral y variaciones_base 2022.xlsx`) | 1937-07 a 2026-11, mensual | 1 índice + variaciones | `ine_ipc` | soportada |
| 2 | IPC división/producto (`SERIE PAÍS_DivGrClScPr_Desde Octubre 2022.xlsx`) | 2022-10 a 2026-11, mensual | 668 | ninguno | no soportada |
| 3 | ECH0013 desempleo (`ECH0013.xlsx`) | 2006-01 a 2026-10, mensual/trimestral/anual | 15 (medidas) | `ine_ech` | soportada |
| 4 | ECH ingresos (`ECHING07.xlsx`) | 2016 a 2026-T3, trimestral/anual | 10 | ninguno | no soportada |
| 5 | IAI alquileres (`Unidad Reajustable de Alquileres.xls`) | 1979-12 a 2026-08, mensual | 1 | ninguno | no soportada |
| 6 | Proyección de población (`B.1.1 Uruguay (100ymas)2024-2070.xlsx`) | 2024 a 2070, anual | 6 | ninguno | no soportada |
| 7 | ICCV (`ICC C1 B23 M.xlsx`) | 1976-01 a 2026-10, mensual | 3 (medidas) | `ine_icc` | soportada |
| 8 | IMS (`IMS C1 Gral emp M B08.xls`) | 1968-01 a 2026-10, mensual | 4 (medidas) | `ine_ims` | soportada |
| 9 | Censo T6 (`T6 Población ... 1996.xls`) | 1996, corte transversal | — | ninguno | no soportada |
| 10 | Censo V6 (`V 6 Viviendas_Hogares x Localidades.xls`) | 1963/1975/1985/1996 en columnas | — | ninguno | no soportada |

## Planillas soportadas

### 1. IPC general

- Archivo medido: `IPC gral y variaciones_base 2022.xlsx`, 165.436 bytes, sha256
  `74c22b61a0ecd2592a6db35a4607c4c263bad5a9f79b91945b5a9202f5108680`.
- Hoja única `IPC_Cua 2.0`; título, base y filas de variaciones; 1.073 meses seguidos.
- Anclas: 1937-07 = `1,5945e-07`; 2026-11 = `120,189784`; base declarada
  `Octubre 2022 = 100`.
- Notas: la variación mensual publicada se compara con la del índice; un hueco, un mes repetido o un
  índice no positivo rechazan el archivo.
- Checks: `tests/test_ine_ipc.py` con el fixture de 59 meses; la planilla completa se midió el
  2026-12-13 (1.073 meses) y no tiene un test `-m red` propio. `ine_ipc` está en `verificar.py`.

### 3. ECH0013

- Archivo medido: `ECH0013.xlsx`, 3.550.161 bytes, sha256
  `12778e5d7e5aea916941b1302171f5bacf7111ec871e93a073a3ccc855b81d4a`.
- Hoja única `TASA DESEMPLEO`; declara 16.384 columnas y usa seis. Una lectura sin tope pide 1,8 GB;
  el lector lee 32.
- Anclas: 2006-01 total país = `13,195731`; 2026-10 total país = `6,513396`;
  2012-T1 publicado = `6,051884` contra `6,0` del promedio de los meses redondeados;
  2025 anual = `7,451074`.
- Notas: 24 líneas al pie, con las 22 revisiones y la definición de trimestre/anual.
- Checks: `tests/test_ine_ech.py`, incluido el test `-m red` que compara el último mes con la celda
  leída por `openpyxl`.

### 7. ICCV

- Archivo medido: `ICC C1 B23 M.xlsx`, 77.113 bytes, sha256
  `d918b37e338684b9830d6e8cdef2c496b0d995b9e3f20ebfe7f80972e97a0849`.
- Hoja `ICCV_C1`; tres series con distinta cobertura: `iccv` y `iccv_pr` desde 2023-06 (41 meses),
  `iccv_pu` desde 1976-01 (610 meses).
- Anclas 2026-10: `iccv` = `119,312872`; `iccv_pu` = `119,639552`; `iccv_pr` = `119,122899`;
  base `Junio 2023 = 100`.
- Notas: correcciones de 2017-06 a 2017-10 para `iccv_pu`; la serie pública larga no es el índice
  general y no se mezcla con `iccv`.
- Checks: `tests/test_ine_icc.py`; el lector separa las tres series y conserva las correcciones.

### 8. IMS

- Archivo medido: `IMS C1 Gral emp M B08.xls`, 144.384 bytes, sha256
  `4c9392c8b001dc57d4aa0dd9f32eb9b1adff9ac6e7cdec456a4cabd4f79dabe3`.
- Hoja `IMS_CUA1_B08`; 1968-01 a 2026-10, 706 meses; fechas como seriales de Excel.
- Anclas: 1968-01 = `0,000165`; 2026-10 = `533,15`; base `Julio 2008 = 100`.
- Notas: es nominal, no descuenta inflación; los últimos meses vienen redondeados y una variación
  de febrero de 2000 llega como texto `-0,02`; el lector la lee y la verifica igual.
- Checks: `tests/test_ine_ims.py`.

## Planillas no soportadas, con motivo

### 2. IPC división/producto

- `SERIE PAÍS_DivGrClScPr_Desde Octubre 2022.xlsx`, 378.910 bytes, sha256
  `198b7767bb32506e78dae3019974e77b01f05f21724b4455135a5b190d4db2d8`.
- 680 filas × 57 columnas: cinco columnas de códigos jerárquicos (división, grupo, clase, subclase,
  producto), descripción, ponderación y 49 meses desde 2022-10. 668 series contando agregados y
  productos.
- Motivo: no hay lector y el modelo no es una serie única. Un catálogo genérico tendría que guardar
  la jerarquía de códigos y la ponderación; leer «cada fila numérica» mezclaría el índice general, la
  división y el producto como si fueran la misma serie. No se incluye hasta que exista ese modelo.

### 4. ECH ingresos

- `ECHING07.xlsx`, 1.398.855 bytes, sha256
  `bf4c0044551b3a27b78ecd6deddeab807029b4a650b13ed5a479294d8ba9c42a`.
- 588 filas y **16.384 columnas declaradas**: repite la trampa de ECH0013. Las cinco áreas están en
  columnas y las filas son trimestres y totales anuales; son pesos corrientes, no tasas.
- Anclas: 2016-T1 total país = `59.534`; 2026-T3 total país = `121.188`.
- Motivo: no hay lector. El modelo de ECH0013 (tasas por área y frecuencia) no sirve para ingresos
  sin declarar la unidad (pesos) y sin separar el valor locativo. El catálogo genérico necesitaría
  una dimensión de unidad monetaria y de concepto.

### 5. IAI alquileres (URA)

- `Unidad Reajustable de Alquileres.xls`, 121.344 bytes, sha256
  `3f31152f3d81469639806d1e6382da217fa6046c5238f086d80347c9090dba5c`.
- Hoja `URA`; 570 filas × 2 columnas; fechas como seriales de Excel, de 1979-12 a 2026-08.
- Anclas: primera `0,05737`; última `1.937,05`; unidad pesos uruguayos.
- Motivo: no hay lector. Es una serie corta y fácil, pero el catálogo no debe asumir que un `.xls`
  de dos columnas con seriales es la misma forma que el IMS: la unidad y el concepto cambian.

### 6. Proyección de población

- `B.1.1 Uruguay (100ymas)2024-2070.xlsx`, 225.279 bytes, sha256
  `def36b35c130a86c2591c74d2443078b172d903fca582f292d06a6472d0274df`.
- Hoja `Uruguay`; 316 filas × 48 columnas. Los años 2024 a 2070 están en columnas; las filas son
  «Ambos sexos», edades 0 a 100+ y los totales por sexo.
- Anclas: total 2024 = `3.491.764`; total 2070 = `3.043.670`.
- Motivo: no hay lector. Es una matriz de edad y sexo, no una serie temporal por fila. Un lector
  genérico tendría que reconocer la dimensión de edad y el año en la columna; hoy no existe.

## El 2099 de los censos: resuelto desde las celdas

El catálogo del vecino informa `Hasta=2099` en dos cuadros censales. **Ninguna celda dice 2099.**
Son cuadros de corte transversal, no series:

- **T6** (`T6 Población ... 1996.xls`, 61.952 bytes, sha256
  `1354d82cf234ac14c29e71d39f3511e4e30044415e0507d5a267ff1576d97b6d`): tres hojas, la primera
  vacía. `Hoja1` y `Hoja2` traen la población por localidad del censo de 1996; el total de Montevideo
  difiere entre las dos (1.303.182 y 1.344.839), así que son dos universos o dos correcciones y hay
  que decirlo, no elegir uno. No hay eje temporal.
- **V6** (`V 6 Viviendas_Hogares x Localidades.xls`, 26.624 bytes, sha256
  `e66092715a318eb8b7383a7a74bf136df3bbcd40005275022a894a950aacf83a`): una hoja, 27 filas. Los años
  1996, 1985, 1975 y 1963 están en el **encabezado de las columnas**; las filas son localidades. El
  total de Durazno en 1996 es 18.834 viviendas.

Conclusión: el 2099 es un centinela del parser del vecino cuando no encuentra una serie, no un dato.
Se excluyen de un catálogo de series; si se incluyen, tienen que modelarse como corte transversal
(con la dimensión de año en la columna o la hoja) y no como una serie mensual o anual.

## Qué implica para WU-08

- El corpus tiene **cuatro lectores que preservan la semántica** (IPC, ECH0013, ICCV, IMS) y **seis
  planillas que no**: tres necesitan dimensiones que el modelo actual no tiene (jerarquía de
  productos, edad y sexo, corte transversal) y tres necesitan un lector propio antes de discutir un
  catálogo.
- Un catálogo genérico de dos pasos no se justifica con el conteo de series del vecino. Se justifica
  solo si WU-04 muestra preguntas reales que no responden los lectores directos, y si el modelo
  normalizado conserva jerarquía, unidad, edad/sexo y año-en-columna. Hoy no hay evidencia de eso.
- Recomendación: **NO-GO para WU-08** hasta cerrar WU-04 con preguntas reales y hasta que el corpus
  incluya al menos una planilla no soportada convertida en lector con checks semánticos.
