"""Mide desde una conexión uruguaya los lectores que el CI no puede medir.

Uso (desde la raíz del repo, con el paquete instalado):

    python scripts/medir_desde_uruguay.py medicion_uruguay

Escribe <carpeta>/medicion.json con, por lector: si bajó, filas, columnas, bytes, sha256 y la línea de base
de docs/fuentes.json para comparar. Un lector que no baja queda con su motivo, sin cortar a los demás.
No cambia docs/fuentes.json: la línea de base se actualiza aparte, a mano y con la salida a la vista.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from uydatos import bps_observatorio, bps_valores, capas, dinagua, parlamento, verificar

LECTORES = {
    "capas": capas,
    "dinagua": dinagua,
    "bps_valores": bps_valores,
    "bps_observatorio": bps_observatorio,
    "parlamento": parlamento,
}
RAIZ = Path(__file__).resolve().parent.parent


def main(argv: list[str]) -> int:
    salida = Path(argv[1]) if len(argv) > 1 else Path("medicion_uruguay")
    salida.mkdir(parents=True, exist_ok=True)
    manifiesto = json.loads((RAIZ / "docs" / "fuentes.json").read_text(encoding="utf-8"))
    base = {e["lector"]: e for e in manifiesto["fuentes"]}
    resultados = {}
    for nombre, modulo in LECTORES.items():
        try:
            (salida / nombre).mkdir(parents=True, exist_ok=True)
            r = modulo.medir_desde_uruguay(salida / nombre)
            # el mismo sello que usa verificar: bytes y sha256 del archivo, o del conjunto si es carpeta
            n_bytes, sha = verificar.sello(nombre, Path(r["ruta"]))
            entrada = {
                "lector": nombre,
                "ok": True,
                "filas": r.get("filas"),
                "columnas": r.get("columnas"),
                "bytes": n_bytes,
                "sha256": sha,
            }
        except Exception as e:  # noqa: BLE001 - cada lector se mide aparte; el motivo queda en el JSON
            entrada = {"lector": nombre, "ok": False, "motivo": f"{type(e).__name__}: {e}"}
        b = base.get(nombre)
        entrada["linea_base"] = {"filas": b["filas"], "sha256": b["sha256"]} if b else None
        resultados[nombre] = entrada
        estado = "ok" if entrada["ok"] else "FALLA"
        print(f"{nombre:18} {estado:6} filas={entrada.get('filas')}  base={(b or {}).get('filas')}")
    (salida / "medicion.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"escrito: {salida / 'medicion.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
