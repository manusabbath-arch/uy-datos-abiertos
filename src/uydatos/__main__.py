"""`python -m uydatos`: los subcomandos de todos los lectores en un solo lugar.

    python -m uydatos                 # la lista
    python -m uydatos inumet resumen datos/inumet_temp.csv temperatura
    python -m uydatos catalogo inia-precipitacion-temps-extremas-sg

`semanas` y `rut` no estan en la lista a proposito: son modulos de biblioteca, sin CLI propia.
"""

from __future__ import annotations

import sys
from typing import Optional, Sequence

from uydatos import (
    ancap_ventas,
    arce_adjudicaciones,
    arce_llamados,
    bcu,
    bps_observatorio,
    bps_valores,
    capas,
    catalogo,
    censo,
    compras,
    dgi_tasas,
    dgi_vencimientos,
    diea_tierra,
    dinagua,
    elecciones,
    hojas,
    ideuy,
    impo_normas,
    impo_valores,
    ina,
    inac_hacienda,
    inale_leche,
    indec,
    ine_ech,
    ine_icc,
    ine_ims,
    ine_ipc,
    inia,
    inia_grilla,
    inumet,
    inumet_avisos,
    limites,
    mides,
    observatorio,
    opp_fdi,
    ose,
    ose_consumo,
    parlamento,
    parlamento_comisiones,
    red,
    registro,
    rupe,
    salto_grande,
    sanciones,
    senaclaft_pep,
    ursea,
)

_CENTRALES = {
    "ancap_ventas": ancap_ventas,
    "bcu": bcu,
    "bps_observatorio": bps_observatorio,
    "capas": capas,
    "bps_valores": bps_valores,
    "catalogo": catalogo,
    "censo": censo,
    "compras": compras,
    "dgi_tasas": dgi_tasas,
    "dgi_vencimientos": dgi_vencimientos,
    "diea_tierra": diea_tierra,
    "dinagua": dinagua,
    "elecciones": elecciones,
    "hojas": hojas,
    "ideuy": ideuy,
    "impo_normas": impo_normas,
    "arce_adjudicaciones": arce_adjudicaciones,
    "arce_llamados": arce_llamados,
    "opp_fdi": opp_fdi,
    "parlamento_comisiones": parlamento_comisiones,
    "rupe": rupe,
    "senaclaft_pep": senaclaft_pep,
    "impo_valores": impo_valores,
    "inac_hacienda": inac_hacienda,
    "inale_leche": inale_leche,
    "inia_grilla": inia_grilla,
    "indec": indec,
    "ina": ina,
    "inia": inia,
    "ine_ech": ine_ech,
    "ine_ipc": ine_ipc,
    "inumet": inumet,
    "ine_icc": ine_icc,
    "ine_ims": ine_ims,
    "inumet_avisos": inumet_avisos,
    "limites": limites,
    "mides": mides,
    "observatorio": observatorio,
    "ose": ose,
    "ose_consumo": ose_consumo,
    "parlamento": parlamento,
    "ursea": ursea,
    "red": red,
    "salto_grande": salto_grande,
    "sanciones": sanciones,
}

# Un lector que se declara en su módulo (ver `uydatos.registro`) entra solo, si trae `main`.
LECTORES = registro.unir(
    _CENTRALES,
    {n: d["modulo"] for n, d in registro.descubrir().items() if hasattr(d["modulo"], "main")},
    "los subcomandos",
)


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print("uydatos: lectores de datos publicos de Uruguay\n")
        print("  python -m uydatos <lector> [argumentos]\n")
        print("Lectores: " + ", ".join(sorted(LECTORES)))
        return 0
    lector, resto = argv[0], argv[1:]
    if lector not in LECTORES:
        print(f"lector {lector!r} no existe. Hay: {', '.join(sorted(LECTORES))}", file=sys.stderr)
        return 2
    return LECTORES[lector].main(resto)


if __name__ == "__main__":
    sys.exit(main())
