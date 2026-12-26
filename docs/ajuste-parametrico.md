---
description: Calculadora gratuita de ajuste paramétrico para contratos con el Estado uruguayo, con el IPC, el IMS y el ICCV del INE y la nota lista para presentar.
---

# Ajuste paramétrico de precios

Si le vendés al Estado y tu contrato se ajusta con una fórmula paramétrica, esta página hace la cuenta y arma la
nota con cada índice, su mes y su fuente. **La fórmula, los índices y los meses son los que dice tu pliego.**
Lo que escribís queda en tu navegador: no se guarda ni se envía.

<link rel="stylesheet" href="../stylesheets/parametrica.css">
<div id="parametrica" data-indices="../datos/indices.json"><p>Cargando la calculadora. Necesita JavaScript.</p></div>
<script src="../javascripts/parametrica.js"></script>
<script src="../javascripts/parametrica-ui.js"></script>

## Antes de presentarla

- **Mirá los meses en el pliego.** No siempre es el mismo mes para todos los índices: es común que el de salarios
  vaya más atrasado que el IPC.
- **IMS general no es IMS del sector privado, ni un laudo.** Acá solo está cargado el general. Los otros se ponen
  a mano con «Otro índice».
- **Decimales.** Se usan los valores de las planillas del INE con todos sus decimales. Si el organismo usa el
  índice redondeado, puede haber una diferencia de centavos.
- **Umbrales y topes.** Algunos contratos ajustan solo si la variación pasa cierto porcentaje, o cada tantos meses.
  Esta página no los aplica.
- **Construcción.** El ICCV general existe desde junio de 2023. La serie que viene de 1976 es la de viviendas con
  participación pública: son índices distintos.

No es asesoramiento contable ni legal. Las cifras son del Instituto Nacional de Estadística (INE), que no tiene
relación con este sitio.

## La misma cuenta en Python

Los índices los lee [uydatos](index.md), que rechaza una planilla con un mes faltante, repetido o con otra base en
vez de corregirla. Para hacerlo en tus propios sistemas:

```sh
pip install "uydatos[hojas]"
```

```python
from pathlib import Path
from uydatos import ine_ims, ine_ipc

ims = ine_ims.leer(ine_ims.descargar(Path("ims.xls")))["indice"]
ipc = ine_ipc.leer(ine_ipc.descargar(Path("ipc.xlsx")))["indice"]
coeficiente = (
    0.80 * ine_ims.cociente(ims, hasta="2026-10", desde="2025-10")
    + 0.20 * ine_ipc.cociente(ipc, hasta="2026-11", desde="2025-11")
)
print(round(100_000 * coeficiente, 2))
```

¿Falta un índice o la cuenta no coincide con la del organismo?
[Contalo en GitHub](https://github.com/manusabbath-arch/uy-datos-abiertos/issues), sin datos de tu contrato.
