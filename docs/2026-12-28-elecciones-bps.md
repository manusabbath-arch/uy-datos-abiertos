# Elecciones BPS del 22/11/2026: medición (28/12/2026)

La Corte Electoral publicó los resultados de la elección de representantes sociales en el BPS (activos, pasivos y
empresas). `uydatos.elecciones` los lee con `leer_mesas_bps()`, `leer_orden_bps()` y `resumen_bps()`. Issue #130.

## La fuente

Dataset `corte-electoral-elecciones-bps-2026` del catálogo nacional, licencia `odc-uy`. Bajado el 28/12/2026 a las
06:20, hora de Montevideo. Los cuatro CSV son UTF-8 sin BOM, con coma.

| Archivo | Bytes | Filas | sha256 |
|---|---:|---:|---|
| `resultado-sobre-activos.csv` | 108.512 | 3.393 | `816cd087e89fbe8bb3c80dbc633fdc4e81b4e6d53492ae7938bb5c0fd80068d1` |
| `resultado-sobre-pasivos.csv` | 64.384 | 1.925 | `f8507a8b7c01c23a2f6c6e17bf2f2624c5a4e52655570a794fe77160d0ea2129` |
| `resultado-sobre-empresas.csv` | 37.717 | 1.044 | `f0afc021bdb903e244e0c508b41ca99a8a8e8ed0850c6a59e969184ce5d82005` |
| `plan-circuital-de-votacion.csv` | 714.287 | 6.795 | `2648a46c44f1e591010209ce4e9b352919cfd297d8373e06f7de61aeaf30ad28` |

## Lo medido

| Orden | Mesas | De observados | Habilitados | No observados en mesas comunes | Participación sin observados |
|---|---:|---:|---:|---:|---:|
| Activos | 3.393 | 59 | 1.173.398 | 1.002.584 | 85,44 % |
| Pasivos | 1.925 | 19 | 606.619 | 368.254 | 60,71 % |
| Empresas | 1.044 | 19 | 239.399 | 213.896 | 89,35 % |

Votos por hoja, con las mesas de observados:

- Activos: hoja 15, 460.974; hoja 11, 377.996.
- Pasivos: hoja 1, 145.522; hoja 5, 143.924; hoja 2, 21.133.
- Empresas: hoja 25, 82.270; hoja 21, 41.815; hoja 27, 24.202; hoja 30, 17.183.

## Las trampas

1. **Una tabla ancha por orden.** No hay archivo de totales ni desglose largo: cada orden trae siete columnas comunes y
   una por hoja. No hay votos emitidos ni observados por mesa.
2. **La regla de los observados es la del número.** Las 97 mesas con CRV de 9000 o más son las 97 con 0 habilitados y las
   97 con serie `OBSERVADOS`. La regla de las nacionales (0 habilitados y 0 emitidos) no se puede aplicar: falta emitidos.
3. **La coma, no el espacio.** El metadato dice que las series se separan con un espacio. En 414 filas hay coma y en
   ninguna hay espacio.
4. **La misma mesa está en más de un orden**: 217 en activos y pasivos, 240 en activos y empresas, 299 en pasivos y
   empresas. Los habilitados de un orden no se suman con los de otro.
5. **La cuenta cierra en las 6.362 filas**: anulados + en blanco + hojas = no observados. No hay celdas vacías ni mesas
   repetidas.
6. **El plan circuital trae una fila por serie**, no por circuito, y una columna `Orden`. Todas las mesas comunes de los
   resultados están en el plan.

## Lo que no se lee

`integrantes-de-hojas-de-votacion.csv` trae la serie y el número de la credencial cívica de cada candidato, según su
metadato. El archivo no se bajó y el módulo no lo lee, igual que el de las elecciones nacionales.

## Sin medir

La participación real: quien votó observado no figura en su mesa, así que el porcentaje de la tabla queda por debajo.
