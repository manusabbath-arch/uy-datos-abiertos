"""Regresiones con copias sintéticas de dos columnas."""

import pytest

from uydatos import revisiones


@pytest.fixture
def copias(tmp_path):
    def escribir(antes, despues, cabecera="id;valor"):
        a, b = tmp_path / "a.csv", tmp_path / "b.csv"
        a.write_text(f"{cabecera}\n{antes}\n", encoding="utf-8")
        b.write_text(f"{cabecera}\n{despues}\n", encoding="utf-8")
        return a, b

    return escribir


@pytest.mark.parametrize("valor", ["NaN", "+inf", "-Infinity", "1e999"])
def test_no_finitos_se_cuentan(copias, valor):
    a, b = copias("a;10", f"a;{valor}")
    for antes, despues in [(a, b), (b, a)]:
        r = revisiones.revisadas(antes, despues, clave=["id"], valor="valor")
        assert (r["no_numericas"], r["revisadas"], r["mayores"]) == (1, 0, [])


@pytest.mark.parametrize("tolerancia", [-1, float("nan"), float("inf"), "0", True, None])
def test_tolerancia_invalida(copias, tolerancia):
    with pytest.raises(revisiones.RevisionInvalida, match="tolerancia"):
        revisiones.revisadas(*copias("a;10", "a;11"), clave=["id"], valor="valor", tolerancia=tolerancia)


@pytest.mark.parametrize("clave", [[], ["id", "id"], [""]])
def test_clave_solicitada_invalida(copias, clave):
    a, b = copias("a;10", "a;11")
    with pytest.raises(revisiones.RevisionInvalida, match="clave"):
        revisiones.comparar(a, b, clave=clave)
    with pytest.raises(revisiones.RevisionInvalida, match="clave"):
        revisiones.revisadas(a, b, clave=clave, valor="valor")


@pytest.mark.parametrize("fila", ["a", "a;10;sobra", 'a;"10', ";;"])
def test_fila_malformada(copias, fila):
    a, b = copias("a;10", fila)
    with pytest.raises(revisiones.RevisionInvalida, match="fila"):
        revisiones.revisadas(a, b, clave=["id"], valor="valor")
    with pytest.raises(revisiones.RevisionInvalida, match="fila"):
        revisiones.comparar(a, b, clave=["id"])


@pytest.mark.parametrize("cabecera", ["id;valor;id", "id;valor;"])
def test_encabezado_ambiguo(copias, cabecera):
    a, b = copias("a;10;x", "a;11;x", cabecera)
    with pytest.raises(revisiones.RevisionInvalida, match="encabezado"):
        revisiones.comparar(a, b, clave=["id"])
    with pytest.raises(revisiones.RevisionInvalida, match="encabezado"):
        revisiones.revisadas(a, b, clave=["id"], valor="valor")


@pytest.mark.parametrize("filas", [" ;10", "a;10\n a ;20"])
def test_clave_de_fila_ambigua_en_revisadas(copias, filas):
    with pytest.raises(revisiones.RevisionInvalida, match="clave"):
        revisiones.revisadas(*copias(filas, "a;11"), clave=["id"], valor="valor")


def test_delta_fuera_de_rango(copias):
    with pytest.raises(revisiones.RevisionInvalida, match="delta"):
        revisiones.revisadas(*copias("a;-1e308", "a;1e308"), clave=["id"], valor="valor")


def test_permutar_filas_e_invertir_copias(copias):
    a, b = copias("a;10\nb;20", "b;25\na;11")
    r = revisiones.revisadas(a, b, clave=["id"], valor="valor", tolerancia=1)
    inv = revisiones.revisadas(b, a, clave=["id"], valor="valor", tolerancia=1)
    assert r["revisadas"] == inv["revisadas"] == 1
    assert r["mayores"] == [{"clave": ["b"], "antes": 20, "despues": 25, "delta": 5}]
    assert inv["mayores"] == [{"clave": ["b"], "antes": 25, "despues": 20, "delta": -5}]
