# Demos: tres preguntas reales, con su copia, su sello y su rechazo

Cada demo hace una pregunta concreta sobre datos públicos de Uruguay, muestra de dónde salió el
número y **qué se niega a hacer** el lector. Los datos se bajan a `datos/demos/`, que está en
`.gitignore`: este repositorio publica código, no datos.

## Requisitos

Python 3.10 o posterior y el paquete con el extra de planillas (el demo económico lee el XLSX del
IPC; el paquete base no trae `openpyxl`):

```sh
pip install -e ".[hojas]"
# o, con uv en este repo:
uv sync --extra hojas --extra test
```

## Los cuatro

| Demo | Pregunta | Comandos |
|---|---|---|
| `economica.py` | ¿cuánto equivale hoy un monto de 2020, según el IPC? | `bajar` · `reajustar 1000 2020-01 2026-11` |
| `civica.py` | ¿a qué precio se adjudicaron los guantes de látex en 2025? | `bajar 2025` · `ver "guantes de latex" --anio 2025` |
| `territorial.py` | ¿cuánto marcó el río Uruguay en Salto Grande y cuándo se cargó? | `bajar` · `ver 77` |
| `agua.py` | ¿cuántas lecturas de pH pierde un lector que asume un solo separador decimal? | `bajar` · `trampa` · `trampa --localidad Montevideo` |

## Medido el 2026-12-09

**Económica** (`datos/demos/ipc.xlsx`, IPC del INE, 1.073 meses de 1937-07 a 2026-11):

```
IPC 2020-01: 79.38337801608579   IPC 2026-11: 120.18978447
factor: 1.514042 (cociente de índices, 6 decimales)
monto: 1 000.00 → 1 514.04 UYU
```

Bajada 2,1 s, cálculo 6,9 s. El motor es determinista: `Decimal` y `ROUND_HALF_UP` a dos decimales,
escritos en el demo. Pide un mes que el IPC no tiene (`1930-01`) y el lector lo rechaza con el rango
de la serie; no estima.

**Cívica** (`datos/demos/compras-2025.zip`, 27.132.122 bytes de ARCE):

```
# Compras 2025: 140.128 adjudicaciones activas, 333.575 ítems
sin modalidad (el archivo no trae el llamado): 92.246 de 140.128 (65.8 %)
«guantes de latex»: 14 grupo(s) por catálogo, unidad y moneda
- GUANTES DE LATEX DESCARTABLE NO ESTERIL [UNIDAD, UYU] n=72, 12 organismo(s):
  mín 1.04 / mediana 1.13 / máx 10.00
- GUANTES DE LATEX DESCARTABLE NO ESTERIL [CAJA, UYU] n=63, 27 organismo(s):
  mín 0.14 / mediana 113.00 / máx 1 147.54  (22 fuera de rango a revisar)
```

Bajada 10,5 s, consulta 22,7 s. Una búsqueda vacía se rechaza antes de leer el ZIP, con el motivo
del lector: un precio de referencia «de todo» no existe. El año se comprueba contra las fechas del
contenido, no contra el nombre del archivo: un ZIP de 2024 guardado como 2025 se rechaza. Sale con 3
cuando no hay grupos para el texto buscado, y lo dice antes de imprimir los motivos de exclusión.

**Territorial** (`datos/demos/ina/serie_77.csv`, INA, con `datos/demos/ina/ventana.json`):

```
# Salto Grande Arriba (H): m, 31 lecturas de 2026-11-09 a 2026-12-09
última: 2026-12-09 03:00 UTC = 34.74 m
fecha de carga del dato: 2026-12-09 14:39 UTC (hace 0 día(s) locales)
```

Bajada de las seis series 3,7 s, resumen 1,4 s. `bajar` guarda la ventana en `ventana.json` y `ver`
la lee de ahí, así la copia se puede revisar al día siguiente: el rango no se recalcula con el reloj.
Un rango invertido (`bajar --dias -1`) se rechaza antes de salir: el API contestaría `200` con el
cuerpo vacío y eso se podría confundir con «no hay dato».

**Agua** (`datos/demos/ose/fisicoquimico.csv`, 531.679 análisis de OSE, 96.317.443 bytes):

```
# fisicoquimico.csv: 133.287 lecturas de pH
OSE — calidad de agua potable (fisicoquimico) · bajado 2026-12-13 22:34 · 133.287 filas · sha256:ae052ae069d7 · ...

pH, regla estricta: 133.287 lecturas
  con coma decimal:  98.217
  con punto decimal: 35.070

pH, lector que asume coma decimal y descarta fuera de 0-14:
  lecturas:    98.216
  descartadas: 35.071 (26,3 %)
  sin una excepción, sin un aviso.

Dónde duele:
  Montevideo      pierde 35.062 de 54.337 (64,5 %)
  Florida         pierde 8 de 2.026 (0,4 %)

Media: 6,946 con la regla estricta, 6,964 con el lector ingenuo.
Se movió 0,019: el agregado casi no lo muestra.

Valor imposible: pH 251,0 en 2017-T2, Melo (Lab.Reg. Treinta y Tres). Es 1 fila de 133.287.
```

Bajada de los dos archivos 3,5 s; `trampa` 9 s y **sin salir a la red**: `bajar` deja las URLs de CKAN
en `datos/demos/ose/recursos.json` y el sello las toma de ahí, porque la latencia de CKAN no puede
decidir si el demo cumple el minuto. El recorrido completo, unos 12 s. **El punto decimal es de
Montevideo** (35.062 de 35.070; los otros ocho, de Florida) y el ingenuo lo lee como separador de
miles: `7.5` se vuelve 75, cae fuera del rango 0-14 y se descarta en silencio. La capital pierde el
64,5 % de sus lecturas y el promedio nacional se mueve 0,019: por eso nadie lo nota. El 251,0 se
descarta con el mismo movimiento, y ahí está la diferencia: el lector estricto no lo corrige ni lo
borra, lo declara como extremo y deja la columna sin rango.

## Licencias

| Fuente | Estado al usar el demo |
|---|---|
| INE, IPC | Licencia del endpoint **no verificada**; la copia queda en `datos/` y no se redistribuye |
| ARCE, compras (OCDS) | Conjunto del catálogo nacional bajo DAG; verificar la licencia del recurso usado antes de republicar |
| INA (Argentina), observaciones | API pública del INFORM; no se redistribuyen las copias |
| OSE, calidad de agua | Datos abiertos de OSE en su propio CKAN; la copia de 127 MB queda en `datos/` y no se redistribuye |

El código de los demos es MIT, como el paquete. La licencia del código no concede permisos sobre los
datos.

## Qué no prueban

- No son un benchmark: no comparan esta vía con la web de la fuente ni con otras implementaciones.
- No miden adopción ni uso: son recorridos reproducibles, no indicadores.
- Los números son de la copia del día. Un archivo republicado cambia los totales; el sello de cada
  salida dice qué se leyó.
