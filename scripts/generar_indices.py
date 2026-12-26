"""Genera `docs/datos/indices.json`: los índices del INE que usa la calculadora de ajuste paramétrico.

**Sale a la red.** Lo corre el workflow `docs` antes de publicar el sitio; el archivo no se versiona
(`.gitignore`). Los valores pasan por los lectores estrictos del paquete. Si una planilla no baja o el lector
la rechaza, esa serie sale con `disponible: false` y su motivo, y el resto se publica igual: la calculadora
deja cargar valores a mano.

    python scripts/generar_indices.py
    python scripts/generar_indices.py --salida otro.json
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Optional, Sequence

from uydatos import ine_icc, ine_ims, ine_ipc
from uydatos.errores import DatosInvalidos

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "docs" / "datos" / "indices.json"

#: (lector, archivo, {clave en el JSON: (nombre que ve la persona, serie dentro del lector o None)})
FUENTES = (
    (ine_ipc, "ipc.xlsx", {"ipc": ("IPC, total del país", None)}),
    (ine_ims, "ims.xls", {"ims": ("IMS general", None)}),
    (
        ine_icc,
        "icc.xlsx",
        {
            "iccv": ("ICCV general (construcción)", "iccv"),
            "iccv_pu": ("ICCV con participación pública (construcción)", "iccv_pu"),
        },
    ),
)


def _texto(valor: float) -> str:
    """El valor como decimal llano: `repr` daría `7.5e-04` y el navegador lee dígitos, no flotantes."""
    return format(Decimal(repr(valor)), "f")


def generar(carpeta: Path) -> dict:
    """Baja las planillas a `carpeta` y devuelve el contenido de `indices.json`."""
    series: dict[str, dict] = {}
    for lector, archivo, claves in FUENTES:
        try:
            ruta = lector.descargar(Path(carpeta) / archivo)
            bajado = datetime.now(timezone.utc).isoformat(timespec="seconds")
            datos = lector.leer(ruta)
            sello = lector.sello(ruta)
        except (OSError, DatosInvalidos) as e:
            for clave, (nombre, _) in claves.items():
                series[clave] = {"nombre": nombre, "disponible": False, "motivo": str(e), "url": lector.URL}
            continue
        for clave, (nombre, serie) in claves.items():
            indice = datos["series"][serie] if serie else datos["indice"]
            series[clave] = {
                "nombre": nombre,
                "disponible": True,
                "base": datos["base"],
                "fuente": sello["fuente"],
                "url": sello["url"],
                "bajado": bajado,
                "sha256": sello["sha256"],
                # Las marcas de corrección del ICCV son de 2017: solo alcanzan a la serie que tiene esos meses.
                "notas": {m: n for m, n in datos.get("corregidos", {}).items() if m in indice},
                "valores": {m: _texto(indice[m]) for m in sorted(indice)},
            }
    return {"series": series}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python scripts/generar_indices.py", description=__doc__.split("\n")[0])
    ap.add_argument("--salida", type=Path, default=SALIDA)
    args = ap.parse_args(argv)
    with tempfile.TemporaryDirectory() as carpeta:
        datos = generar(Path(carpeta))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("## Índices de la calculadora de ajuste paramétrico\n")
    for serie in datos["series"].values():
        if serie["disponible"]:
            meses = list(serie["valores"])
            print(f"- {serie['nombre']}: {len(meses)} meses, {meses[0]} a {meses[-1]}")
        else:
            print(f"- **{serie['nombre']}: no disponible**, la página pide el valor a mano. Motivo: {serie['motivo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
