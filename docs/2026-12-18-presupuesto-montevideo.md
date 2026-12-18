# Balance de ejecución presupuestal de Montevideo: ejercicio 2025

Medición del 18/12/2026. La [ficha oficial de la Intendencia](https://ckan.montevideo.gub.uy/dataset/balance-de-ejecucion-presupuestal) publica el recurso «Ejecución del Presupuesto 2025»: `60548bde-8956-4525-9368-6ce67d33ac3e`. Se usa esa distribución, no una URL que signifique «último año».

- ZIP: **399.012 bytes**. SHA-256: `2b4690619073bae5295f77ddcdeb628c1031a9b555886c1b89605e9a699ff575`.
- `ingresos_2025.csv`: **242 filas** de datos; `egresos_2025v2.csv`: **20.949**. Coma como delimitador, UTF-8 (el lector admite BOM), punto decimal en los importes.
- Los importes están en pesos uruguayos. El lector devuelve `Decimal` y conserva los códigos como texto. Los importes negativos no son errores de lectura: se observaron **43** en `ingresos.monto_recaudado` y **127** en `egresos.monto_incorporado`.

## Qué no demuestra el balance

Los [metadatos de tablas desde 2022](https://ckan-data.montevideo.gub.uy/dataset/bc456d93-857e-4d27-b170-8c1a6580c8e8/resource/d9a60cc7-9cb4-4253-864e-ccf3452175a8/download/metadatos_a_partir_2022v2.txt) no coinciden con todos los nombres del CSV de 2025: el CSV de ingresos trae `monto_recaudado`, no `monto_incorporado`. En egresos, los metadatos describen `monto_incorporado` como ejecutado; la columna no acredita pago. El lector conserva las dos tablas separadas, sin renombrar columnas ni sumar filas. La ficha oficial también advierte que desde el ejercicio 2023 cambió el criterio con que se presentan recursos por financiamiento de terceros. Este lector no empalma años ni presume que los códigos presupuestales sean códigos del INE. La validación exige los campos de ejercicio, balance, identificación presupuestal e importes explícitos de cada tabla; no fija el encabezado completo. Conserva columnas adicionales si no están duplicadas.

## Conciliación con la Rendición

La función separada `ingresos_gobierno_nacional()` calcula solo el subtotal de origen nacional y marca como conciliada únicamente la copia cuyo hash coincide con la cotejada contra el estado 3.4.1 de la Rendición. La [conciliación cuenta por cuenta](2026-12-18-conciliacion-ingresos-montevideo.md) explica por qué no se publica un total general a partir de la suma del CSV.

## Verificación

```bash
uv run --with pytest --with-editable . pytest -q -m red tests/test_presupuesto_montevideo.py
uv run --with-editable . python -m uydatos.verificar presupuesto_montevideo
```

El test de red fija el hash y las filas de la copia medida; un hash distinto exige revisar y documentar la revisión. El verificador muestra la forma de las tablas sin publicar importes. Para leer una copia guardada sin salir a la red:

```python
from pathlib import Path

from uydatos import presupuesto_montevideo

balance = presupuesto_montevideo.leer(Path("balancepresupuesto2025.zip"))
print(balance["ejercicio"], balance["moneda"], balance["procedencia"]["filas"])
```

Para la copia medida imprime `2025 UYU 21191`. El sello identifica los bytes leídos; en un archivo local, `bajado` es la fecha de modificación de la copia, no la fecha de publicación oficial.
