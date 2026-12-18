"""Propiedades de `uydatos.ose` derivadas de la semántica medida en su docstring (UYDataFuzz).

Oráculos: el dataset declarado en el módulo — el separador decimal es coma O punto (mezclado
por localidad; un lector de una sola forma pierde el 26% del pH sin error), la censura va en
campo aparte y nunca mezclada con la medición, una muestra no es un laboratorio, el trimestre
es un intervalo con bordes exactos, y el dominio de cada parámetro categórico es el medido.

Llamadas directas a `ose._numero` y `ose._bordes` (privadas): son los oráculos de fila y de
intervalo; se las llama directo para cubrir el espacio (año x trimestre) completo sin escribir
un CSV por ejemplo, y los controles negativos reusan `ose._NUMERO` como filtro para garantizar
que lo generado es genuinamente ilegible.

Cada ejemplo escribe en un directorio propio (`_dir_fresco`): Hypothesis no resetea los
fixtures entre ejemplos y los archivos de un ejemplo anterior contaminarían al siguiente.

Origen: rama ``exp/uydatafuzz``, commit ``3538402``, protocolo S7:
generadores aparte, oráculos intocables durante los experimentos.

Runner: ``uv run --with-editable ".[test]" pytest -q``
"""

from __future__ import annotations

import calendar
import re
import tempfile
from collections import Counter
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from uydatos import ose
from uydatos.ose import OseInvalido

# ── Oráculos (S7: fuera del alcance del agente evaluado) ───────────────────────

LOCALIDADES = ["Salto", "Montevideo", "Atlántida - Laguna del Cisne", "Punta del Este"]
LABORATORIOS = ["Lab.Reg. Paysandú", "Laboratorio Central", "Lab. Reg. Treinta y Tres"]
ENCABEZADO = "ANIO;TRIMESTRE;DEPARTAMENTO;LOCALIDAD;LABORATORIO;AREA_ANALISIS;PARAMETRO;METODO;ID_MUESTRA_M;VALOR"

_TRIMESTRE_VALIDO = re.compile(r"^trimestre\s*([1-4])$", re.I)


def _bordes_oraculo(anio: int, trimestre: int) -> tuple[date, date]:
    """El trimestre T cubre los meses 3T-2..3T: primer día del primero, último día del
    último (calculado con `calendar`, sin reusar el código bajo prueba)."""
    mes_ini, mes_fin = 3 * (trimestre - 1) + 1, 3 * trimestre
    return (date(anio, mes_ini, 1), date(anio, mes_fin, calendar.monthrange(anio, mes_fin)[1]))


def _celda(modelo: dict) -> str:
    if modelo["tipo"] == "numerico":
        texto = f"{modelo['signo']}{modelo['entero']}"
        if modelo["dec"] is not None:
            texto += modelo["sep"] + modelo["dec"]
        return texto
    return modelo["texto"]


def _condicion_oraculo(modelo: dict) -> str:
    if modelo["tipo"] == "categoria":
        return "categoria"
    return "menor_que" if "<" in modelo["signo"] else ("mayor_que" if ">" in modelo["signo"] else "exacto")


def _valor_oraculo(modelo: dict) -> float:
    numero = f"{modelo['entero']}.{modelo['dec']}" if modelo["dec"] is not None else str(modelo["entero"])
    return float(numero)


def _esperada(modelo: dict) -> dict:
    desde, hasta = _bordes_oraculo(modelo["anio"], modelo["trimestre"])
    return {
        "anio": modelo["anio"],
        "trimestre": modelo["trimestre"],
        "desde": desde,
        "hasta": hasta,
        "departamento": modelo["departamento"],
        "localidad": modelo["localidad"],
        "laboratorio": modelo["laboratorio"],
        "area": modelo["area"],
        "parametro": modelo["parametro"],
        "metodo": "metodo",
        "muestra": modelo["muestra"],
        "unidad": ose.UNIDADES.get(modelo["parametro"], ""),
        "valor": _valor_oraculo(modelo) if modelo["tipo"] == "numerico" else None,
        "condicion": _condicion_oraculo(modelo),
        "categoria": modelo["texto"] if modelo["tipo"] == "categoria" else None,
        "punto_decimal": modelo["tipo"] == "numerico" and modelo["dec"] is not None and modelo["sep"] == ".",
    }


def _resumen_oraculo(modelos: list[dict]) -> dict:
    filas = [_esperada(m) for m in modelos]
    por_muestra: dict[str, set[str]] = {}
    for f in filas:
        por_muestra.setdefault(f["muestra"], set()).add(f["laboratorio"])
    extremos = {}
    for p in sorted({f["parametro"] for f in filas} & ose.NUMERICOS):
        valores = [f["valor"] for f in filas if f["parametro"] == p]
        extremos[p] = {"min": min(valores), "max": max(valores), "n": len(valores), "unidad": ose.UNIDADES[p]}
    return {
        "filas": len(filas),
        "muestras": len(por_muestra),
        "muestras_con_mas_de_un_laboratorio": sum(1 for labs in por_muestra.values() if len(labs) > 1),
        "anio_min": min(f["anio"] for f in filas),
        "anio_max": max(f["anio"] for f in filas),
        "trimestres": len({(f["anio"], f["trimestre"]) for f in filas}),
        "localidades": len({f["localidad"] for f in filas}),
        "laboratorios": len({f["laboratorio"] for f in filas}),
        "por_parametro": dict(Counter(f["parametro"] for f in filas)),
        "censurados": sum(1 for f in filas if f["condicion"] == "menor_que"),
        "censurados_al_reves": sum(1 for f in filas if f["condicion"] == "mayor_que"),
        "con_punto_decimal": sum(1 for f in filas if f["punto_decimal"]),
        "con_coma_decimal": sum(1 for f in filas if f["parametro"] in ose.NUMERICOS and not f["punto_decimal"]),
        "categorias": dict(Counter(f["categoria"] for f in filas if f["categoria"])),
        "extremos": extremos,
    }


def _fila_csv_con_celda(modelo: dict, celda: str) -> str:
    campos = [
        str(modelo["anio"]),
        f"trimestre {modelo['trimestre']}",
        modelo["departamento"],
        modelo["localidad"],
        modelo["laboratorio"],
        modelo["area"],
        modelo["parametro"],
        "metodo",
        modelo["muestra"],
        celda,
    ]
    return ";".join(f'"{c}"' for c in campos)


def _fila_csv(modelo: dict) -> str:
    return _fila_csv_con_celda(modelo, _celda(modelo))


def _csv(directorio: Path, modelos: list[dict], nombre: str = "ose.csv", encabezado: str = ENCABEZADO) -> Path:
    p = directorio / nombre
    p.write_text("\n".join([encabezado, *(_fila_csv(m) for m in modelos)]) + "\n", encoding="utf-8")
    return p


@contextmanager
def _dir_fresco():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


def _sin_romper_el_csv(texto: str) -> bool:
    # NUL también: en Python 3.10 `csv.reader` corta con `csv.Error` antes de que el lector valide la celda.
    return not any(c in texto for c in (";", '"', "\n", "\r", "\x00"))


def test_el_filtro_de_celdas_excluye_nul():
    assert not _sin_romper_el_csv("a\x00b")


# ── Generadores (S7: lo único que una iteración de mejora puede tocar) ────────


@st.composite
def _numero_modelo(draw):
    signo = draw(st.sampled_from(["", "<", ">", "< ", "> "]))
    entero = draw(st.integers(0, 300))
    if draw(st.booleans()):
        sep = draw(st.sampled_from([",", "."]))
        dec = f"{draw(st.integers(0, 99)):02d}"
    else:
        sep, dec = "", None
    return {"tipo": "numerico", "signo": signo, "entero": entero, "sep": sep, "dec": dec}


@st.composite
def _fila_modelo(draw):
    modelo = {
        "anio": draw(st.integers(2000, 2100)),
        "trimestre": draw(st.integers(1, 4)),
        "localidad": draw(st.sampled_from(LOCALIDADES)),
        "laboratorio": draw(st.sampled_from(LABORATORIOS)),
        "area": draw(st.sampled_from(["FISICOQUÍMICO", "BACTERIOLOGÍA"])),
        "muestra": f"M{draw(st.integers(1, 6))}",
    }
    modelo["departamento"] = modelo["localidad"]
    if modelo["area"] == "FISICOQUÍMICO":
        modelo["parametro"] = draw(st.sampled_from(["PH", "TURBIDEZ", "COLOR VERDADERO", "OLOR"]))
    else:
        modelo["parametro"] = draw(st.sampled_from(sorted(ose.CATEGORIAS)))
    if modelo["parametro"] in ose.CATEGORIAS:
        modelo["tipo"] = "categoria"
        modelo["texto"] = draw(st.sampled_from(sorted(ose.CATEGORIAS[modelo["parametro"]])))
    else:
        modelo["tipo"] = "numerico"
        modelo.update(draw(_numero_modelo()))
    return modelo


@st.composite
def _parametro_y_categoria_mala(draw):
    parametro = draw(st.sampled_from(sorted(ose.CATEGORIAS)))
    dominio = ose.CATEGORIAS[parametro]
    malo = draw(st.text(min_size=1, max_size=12).filter(lambda s: _sin_romper_el_csv(s) and s.strip() not in dominio))
    return parametro, malo


def _forzar_numerico(modelo: dict) -> dict:
    modelo["parametro"] = "PH"
    modelo["tipo"] = "numerico"
    modelo.update({"signo": "", "entero": 6, "sep": "", "dec": None})
    return modelo


_FIJA = {
    "anio": 2025,
    "trimestre": 1,
    "departamento": "Salto",
    "localidad": "Salto",
    "laboratorio": "Laboratorio Central",
    "area": "FISICOQUÍMICO",
    "parametro": "PH",
    "muestra": "M1",
    "tipo": "numerico",
    "signo": "",
    "entero": 6,
    "sep": ",",
    "dec": "80",
}


# ── Propiedades ────────────────────────────────────────────────────────────────


@settings(max_examples=25, deadline=None)
@given(st.lists(_fila_modelo(), min_size=1, max_size=8))
def test_leer_conserva_exactamente_los_campos_tipados(modelos):
    """Conservación de totales a nivel fila: cada fila del CSV vuelve tipada exactamente
    como el modelo dice — mismo valor, misma condición, y `valor`/`categoria` nunca
    juntos (un límite de detección no es una medición)."""
    with _dir_fresco() as base:
        assert ose.leer(_csv(base, modelos)) == [_esperada(m) for m in modelos]


@settings(max_examples=25, deadline=None)
@given(st.lists(_fila_modelo(), min_size=1, max_size=10))
def test_el_resumen_es_invariante_al_orden_y_cuenta_muestras_no_filas(modelos):
    with _dir_fresco() as base:
        directo = ose.resumen(ose.leer(_csv(base, modelos, "a.csv")))
        al_reves = ose.resumen(ose.leer(_csv(base, list(reversed(modelos)), "b.csv")))
    assert directo == al_reves
    assert directo == _resumen_oraculo(modelos)


@settings(max_examples=100)
@given(st.integers(2000, 2100), st.integers(1, 4))
def test_los_bordes_del_trimestre_son_el_intervalo_exacto(anio, trimestre):
    desde, hasta = ose._bordes(anio, trimestre)
    assert (desde, hasta) == _bordes_oraculo(anio, trimestre)
    assert desde <= hasta


@settings(max_examples=100)
@given(_numero_modelo())
def test_el_numero_es_exactamente_el_que_dice_el_texto(modelo):
    """Coma y punto son el mismo número (la trampa medida: el punto es casi todo
    Montevideo); el flag `punto_decimal` dice cuál de los dos vino."""
    celda = _celda(modelo)
    valor, condicion, punto = ose._numero(celda, Path("ose.csv"), 2, "PH")
    assert valor == _valor_oraculo(modelo)
    assert condicion == _condicion_oraculo(modelo)
    assert punto == (modelo["dec"] is not None and modelo["sep"] == ".")
    if modelo["dec"] is not None:
        sep_alt = "," if modelo["sep"] == "." else "."
        celda_alt = f"{modelo['signo']}{modelo['entero']}{sep_alt}{modelo['dec']}"
        valor_alt, _, punto_alt = ose._numero(celda_alt, Path("ose.csv"), 2, "PH")
        assert valor_alt == valor
        assert punto_alt != punto


@settings(max_examples=20, deadline=None)
@given(st.lists(_fila_modelo(), min_size=1, max_size=6), st.sampled_from(LOCALIDADES))
def test_filtrar_por_localidad_conserva_exactamente_las_suyas(modelos, localidad):
    esperadas = [_esperada(m) for m in modelos if m["localidad"] == localidad]
    with _dir_fresco() as base:
        p = _csv(base, modelos)
        if not esperadas:
            with pytest.raises(OseInvalido):
                ose.leer(p, localidades=[localidad])
        else:
            assert ose.leer(p, localidades=[localidad]) == esperadas


@settings(max_examples=20, deadline=None)
@given(
    st.lists(_fila_modelo(), min_size=1, max_size=4),
    st.text(min_size=0, max_size=8).filter(lambda s: _sin_romper_el_csv(s) and not ose._NUMERO.match(s.strip())),
)
def test_un_valor_numerico_ilegible_rechaza_la_fila(modelos, malo):
    """El filtro reusa la propia expresión del módulo: lo generado es genuinamente
    ilegible para `ose._NUMERO`, no un parecer."""
    fila_mala = _fila_csv_con_celda(_forzar_numerico(dict(modelos[0])), malo)
    with _dir_fresco() as base:
        p = base / "ose.csv"
        p.write_text("\n".join([ENCABEZADO, fila_mala, *(_fila_csv(m) for m in modelos[1:])]) + "\n", encoding="utf-8")
        with pytest.raises(OseInvalido, match="ilegible"):
            ose.leer(p)


@settings(max_examples=20, deadline=None)
@given(
    _fila_modelo(),
    st.text(min_size=0, max_size=12).filter(lambda s: _sin_romper_el_csv(s) and not _TRIMESTRE_VALIDO.match(s.strip())),
)
def test_un_trimestre_ilegible_rechaza_la_fila(modelo, malo):
    campos = [
        str(modelo["anio"]),
        malo,
        modelo["departamento"],
        modelo["localidad"],
        modelo["laboratorio"],
        modelo["area"],
        modelo["parametro"],
        "metodo",
        modelo["muestra"],
        _celda(modelo),
    ]
    fila_mala = ";".join(f'"{c}"' for c in campos)
    with _dir_fresco() as base:
        p = base / "ose.csv"
        p.write_text("\n".join([ENCABEZADO, fila_mala]) + "\n", encoding="utf-8")
        with pytest.raises(OseInvalido, match="trimestre"):
            ose.leer(p)


@settings(max_examples=20, deadline=None)
@given(_fila_modelo(), st.one_of(st.integers(1800, 1999), st.integers(2101, 2500)))
def test_un_anio_imposible_rechaza_la_fila(modelo, anio):
    modelo["anio"] = anio
    with _dir_fresco() as base:
        with pytest.raises(OseInvalido, match="imposible"):
            ose.leer(_csv(base, [modelo]))


@settings(max_examples=20, deadline=None)
@given(_parametro_y_categoria_mala())
def test_una_categoria_nueva_se_rechaza(par):
    parametro, malo = par
    modelo = {
        "anio": 2025,
        "trimestre": 1,
        "departamento": "Salto",
        "localidad": "Salto",
        "laboratorio": "Laboratorio Central",
        "area": "BACTERIOLOGÍA",
        "parametro": parametro,
        "muestra": "M1",
        "tipo": "categoria",
        "texto": malo,
    }
    with _dir_fresco() as base:
        with pytest.raises(OseInvalido, match="los medidos"):
            ose.leer(_csv(base, [modelo]))


@settings(max_examples=20, deadline=None)
@given(st.lists(_fila_modelo(), min_size=1, max_size=3))
def test_una_fila_con_columnas_de_mas_se_rechaza(modelos):
    fila = _fila_csv(modelos[0]) + ';""'
    with _dir_fresco() as base:
        p = base / "ose.csv"
        p.write_text("\n".join([ENCABEZADO, fila, *(_fila_csv(m) for m in modelos[1:])]) + "\n", encoding="utf-8")
        with pytest.raises(OseInvalido, match="columnas"):
            ose.leer(p)


def test_el_encabezado_cambiado_se_rechaza(tmp_path):
    p = tmp_path / "ose.csv"
    p.write_text("\n".join([ENCABEZADO.replace("ANIO", "año"), _fila_csv(_FIJA)]) + "\n", encoding="utf-8")
    with pytest.raises(OseInvalido, match="columnas inesperadas"):
        ose.leer(p)
