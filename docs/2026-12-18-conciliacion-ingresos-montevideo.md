# Montevideo 2025: conciliación de ingresos con la Rendición

La Intendencia enlaza la **Rendición de Cuentas y Balance de Ejecución Presupuestal 2025** desde su portal de transparencia. En la copia consultada el 18/12/2026, el estado **3.4.1, Ejecución del presupuesto con relación a los recursos**, ocupa las páginas físicas 580 a 586. El estado 3.4.2, Financiamiento de Terceros, está en la página 587 y no se incluyó en la comparación.[1][2]

## Resultado

Se enfrentó el estado 3.4.1 con `ingresos_2025.csv` por **código de cuenta**, sin homologar nombres ni financiamiento. Las **241 cuentas codificadas** son las mismas en las dos publicaciones y coinciden una por una en los importes: `monto_autorizado` del CSV contra **Estimado** en el PDF y `monto_recaudado` contra **Recaudado**.[2][3]

| Alcance | Estimado / autorizado (UYU) | Recaudado (UYU) |
|---|---:|---:|
| Origen nacional, subtotal impreso (3.4.1 B, p. 586) | 3.230.745.810 | 3.151.084.614 |
| Origen nacional, suma CSV (`ING_GOB`, 3 cuentas) | 3.230.745.810 | 3.151.084.614 |
| Total Recursos impreso (3.4.1, p. 586) | 36.062.704.277 | 33.757.218.496 |
| Suma de las 241 cuentas conciliadas, tanto PDF como CSV | 36.062.704.277 | 33.757.218.499 |
| Suma de las 242 filas del CSV **sin filtro** | 36.062.704.277 | 34.588.076.149 |

La diferencia entre las dos últimas filas es **830.857.650 UYU**: el CSV añade una fila `OTROS INGRESOS` **sin código de cuenta**, que no figura como cuenta en ese estado. Al excluirla, la suma de detalle aún supera por **3 UYU** el total impreso. El origen de esos tres pesos no se verificó; no se presume redondeo ni se ajusta la cifra. Por eso el módulo no expone un «total general» ni mezcla esta comparación con préstamos, egresos o pagos.[2][3]

## Qué expone el lector

`ingresos_gobierno_nacional(ruta)` calcula solo el subtotal de las cuentas `11200008`, `11200009` y `11200017` del ZIP suministrado, en pesos corrientes y con su sello. `conciliado_con_rendicion` es `True` únicamente si su SHA-256 coincide con la copia cotejada; una copia distinta puede cumplir el esquema sin haber sido conciliada. La URL del sello identifica el catálogo de referencia, no autentica un ZIP local. Si falta una cuenta, aparece repetida, entra una cuarta o cambian el capítulo u origen de una de esas filas, rechaza el agregado. No es un cálculo de todas las transferencias nacionales ni una generalización a otros ejercicios.[2][3]

```python
from pathlib import Path

from uydatos.presupuesto_montevideo import ingresos_gobierno_nacional

r = ingresos_gobierno_nacional(Path("balancepresupuesto2025.zip"))
print(r["monto_autorizado"], r["monto_recaudado"])
# 3230745810 3151084614
```

## Reproducir la comprobación

PDF: 50.458.257 bytes, SHA-256 `71e2edf45e87e147d55b0ca597f74f0e64d4917ae169a1b3a477cf5ed329a18f`. ZIP: 399.012 bytes, SHA-256 `2b4690619073bae5295f77ddcdeb628c1031a9b555886c1b89605e9a699ff575`. No se versionan las copias. El test de red valida el ZIP y fija el subtotal contra los importes cotejados del PDF:[2][3]

```sh
uv run --with pytest --with-editable . pytest -q -m red tests/test_presupuesto_montevideo.py
```

Para repetir el cotejo de cuentas, guardar el PDF enlazado como `rendicion.pdf` y el ZIP como `balancepresupuesto2025.zip`. Este fragmento usa PyMuPDF **solo para la auditoría**, no es una dependencia de `uydatos`:

```python
import re
from decimal import Decimal
from pathlib import Path

import pymupdf

from uydatos.presupuesto_montevideo import leer

pdf = {}
with pymupdf.open("rendicion.pdf") as documento:
    for pagina in range(580, 587):
        for linea in documento[pagina - 1].get_text(sort=True).splitlines():
            partes = re.split(r" {2,}", linea.strip())
            if not re.fullmatch(r"[0-9]{8}", partes[0]):
                continue
            cuenta = partes[0]
            assert cuenta not in pdf, cuenta
            numeros = [Decimal(x.replace(".", "")) for x in partes[2:] if re.fullmatch(r"-?[0-9.]+", x)]
            assert len(numeros) >= 2, linea
            pdf[cuenta] = tuple(numeros[:2])

filas = leer(Path("balancepresupuesto2025.zip"))["ingresos"]
codificadas = [fila for fila in filas if fila["cuenta"]]
csv_por_cuenta = {f["cuenta"]: (f["monto_autorizado"], f["monto_recaudado"]) for f in codificadas}
assert len(csv_por_cuenta) == len(codificadas) == 241
assert pdf == csv_por_cuenta
print(len(pdf), sum(importe[1] for importe in pdf.values()))
# 241 33757218499
```

## Sources

[1] https://montevideo.gub.uy/transparencia/presupuesto-quinquenal-y-ejecucion-presupuestal/balance-2025
[2] https://imnube.montevideo.gub.uy/share/s/E-_MsCSdQ-uflT_4o6Fd6A
[3] https://ckan.montevideo.gub.uy/dataset/balance-de-ejecucion-presupuestal
