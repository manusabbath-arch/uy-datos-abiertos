"""Genera `docs/estado-fuentes.md` desde la línea de base y los pendientes.

No sale a la red: lee `docs/fuentes.json`, `fuentes.FUENTES` y `verificar.PENDIENTES`.
La página es un snapshot de lo commiteado, no un ping en vivo.

    python scripts/generar_estado.py           # escribe
    python scripts/generar_estado.py --check   # sale 1 si está desactualizado
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "docs" / "estado-fuentes.md"
BASELINE = RAIZ / "docs" / "fuentes.json"


def _sha_corto(sha: str) -> str:
    return sha[:12] if sha else "—"


def render() -> str:
    sys.path.insert(0, str(RAIZ / "src"))
    from uydatos import fuentes, verificar

    informe = json.loads(BASELINE.read_text(encoding="utf-8"))
    por_lector = {f["lector"]: f for f in informe["fuentes"]}
    pendientes = verificar.PENDIENTES
    cadencia = fuentes.CADENCIA

    ok = no_ok = 0
    filas_tabla = []
    for nombre in sorted(fuentes.FUENTES):
        fila = por_lector.get(nombre)
        if nombre in pendientes:
            estado = "no se verifica"
            no_ok += 1
        elif fila and fila.get("ok"):
            estado = "ok"
            ok += 1
        else:
            estado = "sin forma"
            no_ok += 1
        filas_n = fila["filas"] if fila and fila.get("ok") else "—"
        sha = _sha_corto(fila["sha256"] if fila else "")
        filas_tabla.append(f"| `{nombre}` | {estado} | {filas_n} | `{sha}` |")

    lineas = [
        "# Estado de las fuentes",
        "",
        f"Snapshot de la línea de base commiteada (`docs/fuentes.json`, informe del **{informe['fecha']}**).",
        "Esta página **no es un ping** y no sale a la red: se regenera con",
        "`python scripts/generar_estado.py` cuando cambia el JSON o un `SIN_VERIFICAR`.",
        "El trabajo de los lunes compara contra esta misma línea de base; si una fuente se movió",
        "o cambió de columnas, el resumen del workflow lo dice.",
        "",
        f"**{ok}** con forma en la línea de base · **{no_ok}** no se verifican o no tienen forma ·",
        f"**{len(fuentes.FUENTES)}** en el manifiesto.",
        "",
        "## Cadencia",
        "",
        "Fuentes que se republican solas: su fecha en el catálogo cambia todos los días y no dice",
        "que el contrato se haya movido. El aviso semanal las distingue para no gritar en falso.",
        "",
    ]
    if cadencia:
        lineas.append("| Lector | Cadencia |")
        lineas.append("|---|---|")
        for n, c in sorted(cadencia.items()):
            lineas.append(f"| `{n}` | {c} |")
        lineas.append("")
    else:
        lineas.append("Ninguna declarada.")
        lineas.append("")

    lineas += [
        "## Manifiesto",
        "",
        "| Lector | Estado | Filas | sha256 |",
        "|---|---|---:|---|",
        *filas_tabla,
        "",
        "## No se verifican",
        "",
        "Motivo medido (`verificar.PENDIENTES` / `SIN_VERIFICAR` en el módulo). No se inventa una",
        "fila de línea de base ni se sortea un 403.",
        "",
    ]
    for nombre in sorted(pendientes):
        lineas.append(f"### `{nombre}`")
        lineas.append("")
        lineas.append(pendientes[nombre])
        lineas.append("")

    lineas += [
        "## Qué no cubre",
        "",
        "- Un host que no contesta en una corrida (eso va al resumen `No contestaron` del workflow).",
        "- Fuentes retiradas: este paquete no tiene lectores dados de baja; si alguno sale del",
        "  manifiesto, desaparece de esta página.",
        "",
        "[← Inicio](index.md)",
        "",
    ]
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="sale 1 si el archivo no coincide")
    args = ap.parse_args(argv)
    texto = render()
    if args.check:
        actual = SALIDA.read_text(encoding="utf-8") if SALIDA.exists() else ""
        if actual != texto:
            print("docs/estado-fuentes.md desactualizado: corré python scripts/generar_estado.py")
            return 1
        print("docs/estado-fuentes.md al día")
        return 0
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"escribió {SALIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
