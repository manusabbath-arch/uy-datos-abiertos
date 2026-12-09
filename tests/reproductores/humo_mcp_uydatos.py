"""Ejecutar con el entorno MCP 0.21.0 y el ejecutable instalado como único argumento."""

import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

import anyio
from mcp import Client, StdioServerParameters

CSV = Path(__file__).resolve().parents[1] / "fixtures" / "confiabilidad" / "ventas-b.csv"


async def main(ejecutable: str) -> None:
    with tempfile.TemporaryDirectory() as directorio:
        shutil.copyfile(CSV, Path(directorio) / "ancap_ventas.csv")
        parametros = StdioServerParameters(
            command=ejecutable,
            env={"MCP_URUGUAY_CACHE": directorio},
            cwd=directorio,
        )
        async with Client(parametros, read_timeout_seconds=10) as cliente:
            herramientas = {t.name for t in (await cliente.list_tools()).tools}
            assert "ventas_combustible" in herramientas
            r = await cliente.call_tool("ventas_combustible", {})
            assert not r.is_error, r.content
            datos = r.structured_content
            assert datos and len(datos["lineas"]) == 2
            sha = hashlib.sha256(CSV.read_bytes()).hexdigest()
            assert any(
                copia["sha256"] == sha and copia["bytes"] == CSV.stat().st_size for copia in datos["procedencia"]
            ), datos["procedencia"]
            print(f"stdio OK: {len(herramientas)} herramientas; ventas ANCAP verificadas contra {sha}")


if __name__ == "__main__":
    anyio.run(main, sys.argv[1])
