"""Demo cívica: precios unitarios adjudicados de un producto, con su cobertura declarada.

Qué se demuestra: una consulta acotada de compras del Estado que dice de qué año es la copia,
cuántas adjudicaciones entraron, cuántas no declaran modalidad y cuántas no se pudieron agrupar.
El precio sale por (catálogo, unidad, moneda): una caja nunca se compara con una unidad.

Los precios son los **adjudicados** a un proveedor, no precios de lista ni de mercado. Y son
de un año: no son «lo que cuesta» hoy.

Códigos de salida: 0 con grupos, 1 rechazo (archivo, año o argumento), 3 sin grupos para el
texto buscado.

Uso:
    python demos/civica.py bajar 2025
    python demos/civica.py ver "guantes de latex" --anio 2025
    python demos/civica.py ver "guantes de latex" --organismo "Intendencia de Montevideo"
    python demos/civica.py ver ""                    # rechazo: sin texto de búsqueda no hay grupo
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

from uydatos import compras, procedencia

FUENTE = "ARCE, compras (OCDS), ZIP anual"


def _archivo(anio: int) -> Path:
    return Path(f"datos/demos/compras-{anio}.zip")


def bajar(anio: int) -> int:
    destino = compras.descargar(anio, _archivo(anio))
    print(f"guardado: {destino} ({destino.stat().st_size:,} bytes)".replace(",", "."))
    print(procedencia.como_linea(procedencia.sello(FUENTE, ruta=destino)))
    return 0


def _pesos(monto: float) -> str:
    return f"{monto:,.2f}".replace(",", " ")


def ver(buscar: str, anio: int, organismo: str = "") -> int:
    archivo = _archivo(anio)
    try:
        # El lector valida el texto de búsqueda antes de recorrer una adjudicación: preguntarle
        # con una lista vacía devuelve su rechazo sin bajar ni releer los 27 MB.
        compras.precios_de_referencia([], buscar=buscar)
    except ValueError as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    try:
        adjudicaciones = compras.leer_adjudicaciones(archivo)
        total = compras.resumen(adjudicaciones)
        referencia = compras.precios_de_referencia(adjudicaciones, buscar=buscar, organismo=organismo)
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1

    # El nombre del archivo no es prueba del año: el ZIP puede traer otro. Se mira el contenido.
    anios = sorted({a["fecha"].year for a in adjudicaciones if a["fecha"]})
    n = total["adjudicaciones"]
    if n == 0:
        print(f"rechazado: {archivo.name} no trae adjudicaciones", file=sys.stderr)
        return 1
    if anio not in anios:
        print(
            f"rechazado: {archivo.name} no trae adjudicaciones de {anio}; trae {', '.join(map(str, anios))}",
            file=sys.stderr,
        )
        return 1

    sin_modalidad = total["sin_modalidad"]
    print(f"# Compras {anio}: {n:,} adjudicaciones activas, {total['items']:,} ítems".replace(",", "."))
    print("importes por moneda: " + ", ".join(f"{m} {_pesos(v)}" for m, v in total["importes"].items()))
    print(
        f"sin modalidad (el archivo no trae el llamado): {sin_modalidad:,} de {n:,} "
        f"({100 * sin_modalidad / n:.1f} %)".replace(",", ".")
    )
    if len(anios) > 1:
        print(f"atención: el archivo mezcla años: {', '.join(map(str, anios))}")
    print()

    grupos = referencia["grupos"]
    excluidos = referencia["excluidos"]
    if not grupos:
        print(f"sin grupos para «{buscar}»: cambie el texto, el año o el organismo.")
    else:
        print(f"«{buscar}»: {len(grupos)} grupo(s) por catálogo, unidad y moneda")
        for g in grupos[:5]:
            print(
                f"- {g['descripcion']} [{g['unidad'] or 'sin unidad'}, {g['moneda'] or 'sin moneda'}] "
                f"n={g['n']}, {g['organismos']} organismo(s): "
                f"mín {_pesos(g['minimo'])} / mediana {_pesos(g['mediana'])} / máx {_pesos(g['maximo'])}"
            )
            print(f"  adjudicado entre {g['desde']} y {g['hasta']}; {g['n_atipicos']} fuera de rango a revisar")
    if excluidos:
        print("ítems excluidos: " + ", ".join(f"{k} {v}" for k, v in sorted(excluidos.items())))
    print()
    print(procedencia.como_linea(procedencia.sello(FUENTE, ruta=archivo, filas=n)))
    print()
    print("Límites:")
    print("- Es un año: no sirve para decir «lo que cuesta hoy» ni para comparar con precios de mercado.")
    print("- Los precios son unitarios adjudicados; la cantidad y el pliego cambian el valor de la compra.")
    print("- Sin modalidad no se puede decir si fue compra directa: queda desconocida, no se imputa.")
    print("- La licencia es la del conjunto de ARCE que se usó; el ZIP queda en datos/, no se publica.")
    return 0 if grupos else 3


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python demos/civica.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el ZIP anual de adjudicaciones de ARCE (sale a la red)")
    b.add_argument("anio", type=int)
    b.set_defaults(func=lambda a: bajar(a.anio))
    v = sub.add_parser("ver", help="precios de referencia de un producto en el ZIP ya bajado")
    v.add_argument("buscar")
    v.add_argument("--anio", type=int, default=2025)
    v.add_argument("--organismo", default="")
    v.set_defaults(func=lambda a: ver(a.buscar, a.anio, a.organismo))
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
