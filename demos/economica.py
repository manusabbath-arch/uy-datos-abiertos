"""Demo económica: reajustar un monto por IPC entre dos meses, con la copia y su sello.

Qué se demuestra: el número no viaja solo. Salen juntos el índice de los dos meses, el
período, el factor, la regla de redondeo y el sello de la copia (fuente, fecha, bytes,
sha256). Un mes que el IPC no tiene se **rechaza**; no se estima ni se interpola.

El motor es determinista: `Decimal` y `ROUND_HALF_UP` a dos decimales, escritos acá y no
escondidos en el lector. Un contrato puede fijar otro redondeo; entonces se cambia acá.

Uso:
    python demos/economica.py bajar
    python demos/economica.py reajustar 1000 2020-01 2026-11
    python demos/economica.py reajustar 1000 1930-01 2026-11   # rechazo: el IPC arranca en 1937-07
"""

from __future__ import annotations

import argparse
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from uydatos import ine_ipc, procedencia

ARCHIVO = Path("datos/demos/ipc.xlsx")


def bajar() -> int:
    destino = ine_ipc.descargar(ARCHIVO)
    print(f"guardado: {destino} ({destino.stat().st_size:,} bytes)".replace(",", "."))
    print(procedencia.como_linea(ine_ipc.sello(destino)))
    return 0


def reajustar(monto: str, desde: str, hasta: str) -> int:
    try:
        base = Decimal(monto)
        if not base.is_finite() or base < 0:
            raise ValueError(f"monto {monto!r}: se espera un número finito y no negativo")
        datos = ine_ipc.leer(ARCHIVO)
        factor = ine_ipc.cociente(datos["indice"], hasta, desde)
        reajustado = (base * Decimal(str(factor))).quantize(Decimal("0.01"), ROUND_HALF_UP)
    except (FileNotFoundError, ValueError, ine_ipc.IpcInvalido, InvalidOperation) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1

    meses = sorted(datos["indice"])
    print(f"# {datos['base']}; {len(meses)} meses, {meses[0]} a {meses[-1]}")
    print(f"IPC {desde}: {datos['indice'][desde]}   IPC {hasta}: {datos['indice'][hasta]}")
    print(f"factor: {factor:.6f} (cociente de índices, 6 decimales)")
    print(f"monto: {base.quantize(Decimal('0.01'), ROUND_HALF_UP):,.2f} → {reajustado:,.2f} UYU".replace(",", " "))
    print(procedencia.como_linea(ine_ipc.sello(ARCHIVO, filas=len(meses))))
    print()
    print("Límites:")
    print("- Es el IPC general del total del país: no es la fórmula del pliego ni un índice sectorial.")
    print("- El reajuste se aplica a un monto base declarado por quien lo invoca, no a una obligación.")
    print("- La licencia del endpoint del INE no está verificada: esta copia queda en datos/, no se publica.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python demos/economica.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla del IPC del INE (sale a la red)")
    b.set_defaults(func=lambda _: bajar())
    r = sub.add_parser("reajustar", help="reajusta un monto entre dos meses con el IPC")
    r.add_argument("monto", help="monto base, por ejemplo 1000 o 1500.50")
    r.add_argument("desde", help="mes base, AAAA-MM")
    r.add_argument("hasta", help="mes de destino, AAAA-MM")
    r.set_defaults(func=lambda a: reajustar(a.monto, a.desde, a.hasta))
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
