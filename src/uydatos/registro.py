"""El registro de los lectores: cada módulo se declara a sí mismo y las tablas se arman solas.

Medido el 2026-12-17: un lector nuevo tocaba cinco archivos centrales (`__init__.py`, `__main__.py`,
`fuentes.py`, `verificar.py` y `docs/cli.md`), y dos lectores escritos en paralelo (`ose_reservas` y
`ose_consumo`) chocaban entre sí en los cinco. Acá el lector declara en su propio módulo lo que antes
iba en las tablas centrales:

    REGISTRO: registro.Fuente = {...}      # su fila del manifiesto (`fuentes.FUENTES`)

    def verificar_fuente(d: Path) -> dict: # su adaptador (`verificar.VERIFICAR`), o bien
        ...
    SIN_VERIFICAR = "necesita una dirección"   # el motivo (`verificar.PENDIENTES`)

`fuentes`, `verificar` y `__main__` suman lo descubierto a sus tablas, que conservan nombre y forma.
Las tablas centrales siguen valiendo: un lector se migra moviendo su fila y su adaptador a su módulo,
y declararlo en los dos lados se rechaza.

No es una interfaz común de lectura: el adaptador sigue usando la API que su fuente tiene. Lo único
que cambia es dónde vive.
"""

from __future__ import annotations

import importlib
import json
import pkgutil
from pathlib import Path
from types import ModuleType
from typing import Callable, Optional, TypedDict, Union

from uydatos.errores import DatosInvalidos


class RegistroInvalido(DatosInvalidos):
    """Un módulo se declaró a medias, o un lector quedó declarado dos veces."""


class Fuente(TypedDict):
    """Lo que hay que saber para preguntar «¿se movió?», sin recordar una URL."""

    lector: str
    tipo: str  # "catalogo" | "url" | "offline" | "archivo"
    datasets: tuple[str, ...]
    # el nombre del ARCHIVO a buscar entre los recursos, si el lector lo usa: uno solo o uno por dataset
    recurso: Optional[Union[str, dict[str, str]]]
    medido: str  # AAAA-MM-DD, hora de Montevideo
    trampa: str  # una línea, la de la tabla del README


class Declarado(TypedDict):
    """Un lector tal como se declaró en su módulo. `verificar` y `pendiente` se excluyen entre sí."""

    lector: str
    modulo: ModuleType
    fuente: Fuente
    verificar: Optional[Callable[[Path], dict]]
    pendiente: Optional[str]


TIPOS = ("catalogo", "url", "offline", "archivo")

# Los módulos que llaman a `descubrir()` al importarse: importarlos desde acá sería un ciclo. Ninguno
# es un lector, así que no pueden declarar nada.
INFRAESTRUCTURA = frozenset({"__main__", "fuentes", "registro", "verificar"})

_FALTA = object()


def forma(filas: list[dict]) -> dict:
    """La forma de una lista de filas. Cero filas no es una fuente sana: es una fuente vacía."""
    if not filas:
        raise DatosInvalidos("leyó cero filas: una fuente vacía no es una fuente sana")
    return {"filas": len(filas), "columnas": list(filas[0])}


def serie(valores: dict) -> dict:
    """Una serie `{fecha: valor}` tiene la misma forma que una lista, con dos columnas."""
    if not valores:
        raise DatosInvalidos("la serie llegó vacía")
    return {"filas": len(valores), "columnas": ["fecha", "valor"]}


def _declarado(nombre: str, modulo: ModuleType) -> Optional[Declarado]:
    fila = getattr(modulo, "REGISTRO", _FALTA)
    adaptador = getattr(modulo, "verificar_fuente", _FALTA)
    motivo = getattr(modulo, "SIN_VERIFICAR", _FALTA)
    if fila is _FALTA and adaptador is _FALTA and motivo is _FALTA:
        return None
    if fila is _FALTA:
        raise RegistroInvalido(f"{nombre}: declara cómo se verifica pero quedó sin `REGISTRO`")
    if not isinstance(fila, dict):
        raise RegistroInvalido(f"{nombre}: `REGISTRO` es {type(fila).__name__}, no la fila del manifiesto")
    faltan = sorted(set(Fuente.__required_keys__) - set(fila))
    sobran = sorted(set(fila) - set(Fuente.__required_keys__))
    if faltan or sobran:
        raise RegistroInvalido(f"{nombre}: a `REGISTRO` le faltan {faltan} y le sobran {sobran}")
    if fila["lector"] != nombre:
        raise RegistroInvalido(f"{nombre}: `REGISTRO` dice lector {fila['lector']!r}, que no coincide con el módulo")
    if fila["tipo"] not in TIPOS:
        raise RegistroInvalido(f"{nombre}: el tipo {fila['tipo']!r} no es uno de {list(TIPOS)}")
    if adaptador is _FALTA and motivo is _FALTA:
        raise RegistroInvalido(f"{nombre}: no declara ni `verificar_fuente` ni `SIN_VERIFICAR`")
    if adaptador is not _FALTA and motivo is not _FALTA:
        raise RegistroInvalido(f"{nombre}: declara `verificar_fuente` y `SIN_VERIFICAR`; las dos no pueden valer")
    if adaptador is not _FALTA and not callable(adaptador):
        raise RegistroInvalido(f"{nombre}: `verificar_fuente` no es una función")
    if motivo is not _FALTA and not (isinstance(motivo, str) and motivo.strip()):
        raise RegistroInvalido(f"{nombre}: `SIN_VERIFICAR` necesita el motivo escrito, y llegó {motivo!r}")
    return {
        "lector": nombre,
        "modulo": modulo,
        "fuente": fila,
        "verificar": None if adaptador is _FALTA else adaptador,
        "pendiente": None if motivo is _FALTA else motivo,
    }


def descubrir(paquete: Optional[ModuleType] = None) -> dict[str, Declarado]:
    """Los lectores que se declaran en su módulo, por nombre y en orden alfabético. Sin red.

    Importa cada módulo del paquete salvo los de `INFRAESTRUCTURA`. Un módulo que no declara nada no
    entra; uno que se declara a medias se rechaza, porque un lector fuera del manifiesto es una
    fuente que nadie vigila.
    """
    if paquete is None:
        import uydatos as paquete
    declarados: dict[str, Declarado] = {}
    for info in sorted(pkgutil.iter_modules(paquete.__path__), key=lambda i: i.name):
        if info.name in INFRAESTRUCTURA:
            continue
        declarado = _declarado(info.name, importlib.import_module(f"{paquete.__name__}.{info.name}"))
        if declarado is not None:
            declarados[info.name] = declarado
    return declarados


def unir(central: dict, declarado: dict, que: str) -> dict:
    """La tabla central más lo declarado en los módulos. Un lector en los dos lados se rechaza."""
    repetidos = sorted(set(central) & set(declarado))
    if repetidos:
        raise RegistroInvalido(
            f"{', '.join(repetidos)}: en {que} figura dos veces, en la tabla central y en su módulo; "
            "al migrar un lector se borra su entrada central"
        )
    return {**central, **declarado}


def sin_personas(ruta: Path, forma: dict) -> dict:
    """Guarda solo filas y columnas: el sello no escribe datos de nadie en el disco."""
    if not forma["filas"]:
        raise DatosInvalidos("leyó cero filas: una fuente vacía no es una fuente sana")
    ruta.write_text(json.dumps(forma), encoding="utf-8")
    return {"ruta": ruta, **forma}


def por_estacion(filas: list[dict]) -> list[dict]:
    """La primera fila de cada estación, en el orden del archivo, sin tocar sus claves.

    Lo usa el informe de las vistas «del día» (`ultimas_24h`): ese archivo crece a lo largo del día, así que
    contar sus lecturas daría una cifra que depende de la hora del cron. Contar una fila por estación da una
    cifra estable. La columna `estacion` es la que identifica al sensor o al tanque en esos lectores.
    """
    vistos: dict[str, dict] = {}
    for fila in filas:
        vistos.setdefault(fila["estacion"], fila)
    return list(vistos.values())
