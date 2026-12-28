# Salinidad del agua del Sistema Metropolitano: medición (28/12/2026)

OSE publica cada día la conductividad del agua del Sistema Metropolitano y una estimación de cloruros y sodio. Es la
serie que muestra la crisis de 2023. La lee `uydatos.ose_metropolitano`. Issue #76.

## La fuente

Dataset `ose-cloruros-y-sodio-en-agua-potable-sistema-metropolitano` del catálogo nacional, licencia `odc-uy`. Bajado el
28/12/2026 a las 06:20, hora de Montevideo.

| Archivo | Bytes | Filas | sha256 |
|---|---:|---:|---|
| `cond_clo_sod_prom_diario.csv` | 61.876 | 1.437 | `8a32b58ab4b034998499f5f059380627e8acd2405dfb841804f825d44e31679` |
| `metadatos_cond_clo_sod_prom_diario.csv` | 2.489 | 10 | `4eb7f1911a5898f33421571e827615a25119016363576f927470d89928fd0ac1` |

El de datos es ASCII con CRLF, `;`, encabezado entre comillas, fechas `AAAA/MM/DD` y enteros. Va del 2023-01-01 al
2026-12-23. Faltan 16 días en 5 huecos: 14 en 2023 y 2 en 2024. No hay celdas vacías ni fechas repetidas.

## Lo medido y lo estimado

La conductividad se mide en línea. Los cloruros y el sodio «corresponden a estimaciones y no a mediciones directas», dice
la ficha. Los campos del lector lo llevan en el nombre.

| Punto | Conductividad mínima | Conductividad máxima |
|---|---:|---:|
| 4LB | 106 (2023-12-18) | 3.387 (2023-07-07) |
| 5LB | 138 (2024-06-09) | 3.312 (2023-06-01) |
| 6LB | 7 (2026-11-15) | 3.418 (2023-06-17) |

En µS/cm. Ni la ficha ni el metadato dicen qué son 4LB, 5LB y 6LB.

## Las trampas

1. **Nueve sodios negativos.** Por debajo de unos 143 µS/cm la correlación da menos que cero. El lector devuelve `None` y
   los lista en `sodio_negativo`.
2. **De enero a abril de 2026 las estimaciones no salen de la fórmula publicada.**

   | Parámetro | Desde | Hasta | Días | Valores |
   |---|---|---|---:|---:|
   | Cloruros | 2026-01-01 | 2026-04-02 | 76 | 214 |
   | Sodio | 2026-01-01 | 2026-02-24 | 55 | 165 |

   En enero los cloruros publicados están por debajo: el 4 de enero, 6LB tenía 738 µS/cm, se publicaron 39 mg/L y la fórmula
   da 88. Desde el 13 de febrero, con más de 750 µS/cm, están por encima: ese día 4LB tenía 836 µS/cm, se publicaron 195
   y la fórmula da 115. Fuera de esas fechas no se aparta ningún valor. La ficha no lo explica. El lector devuelve lo
   publicado y lo lista en `fuera_de_formula`.
3. **El redondeo de los coeficientes pesa en los valores altos.** A 3.418 µS/cm la fórmula da 1.091 y OSE publica 970. Los
   coeficientes de los cloruros tienen dos a cuatro cifras, y ese redondeo permite hasta 149 mg/L de diferencia. La
   tolerancia del lector se calcula con ese error, para cada conductividad.
4. **7 µS/cm en 6LB el 15 y el 16 de noviembre de 2026**, entre 391 el 14 y 467 el 17. Parece un sensor fuera de servicio.
   La fuente no lo dice, así que el valor se devuelve y se ve en los extremos del resumen.

## Sin medir

- Dónde están 4LB, 5LB y 6LB.
- Por qué cambió la cuenta en 2026. Conviene preguntárselo a OSE.
