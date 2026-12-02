"""Propiedades de `uydatos.rut` derivadas de la especificación (UYDataFuzz, Fase 1).

Oráculos: el algoritmo documentado en el docstring del módulo (pesos 4,3,2,9,8,7,6,5,4,3,2,
módulo 11) y el álgebra del dígito verificador: la verificación equivale a la ecuación única
``sum(d_i * w_i) + 10 * dv = 0 (mod 11)`` (el dv tiene peso efectivo 10), y como ningún peso
efectivo es 0 módulo 11 y dos posiciones adyacentes nunca comparten peso efectivo, toda
sustitución de un dígito y toda transposición de adyacentes desiguales quedan detectadas.

Lo que NO se afirma (y por qué): la cédula usa módulo 10 **por producto**; cambiar un dígito
en 5 en la posición de peso 6 no altera ``(d * 6) % 10`` y la cédula mutada sigue validando.
Es una debilidad del algoritmo oficial, no del código: se pinea como control negativo para que
nadie la «arregle» sin decidirlo conscientemente.

Defectos ya observados en el probe (feature doc, L4), pineados con ``xfail(strict)``: si
alguien los arregla, el XPASS rompe la suite y obliga a revisar el marcado.

Protocolo: ``exp/uydatafuzz/protocolo.md``. Secciones S7: los GENERADORES son lo único que
una iteración de mejora puede tocar; los ORÁCULOS y las propiedades quedan fuera del agente
evaluado.

Runner: ``uv run --python 3.13 --with pytest --with hypothesis --with-editable . pytest -q``
"""

from __future__ import annotations

from hypothesis import assume, example, given, settings
from hypothesis import strategies as st

from uydatos.rut import (
    dv_ci,
    dv_rut,
    es_ci_valida,
    es_rut_valido,
    normalizar,
    validar_ci,
    validar_rut,
)

# ── Oráculos (S7: fuera del alcance del agente evaluado) ───────────────────────


def _dv_oraculo(prefijo_once: str) -> int:
    """El algoritmo de la especificación, escrito de nuevo desde el docstring del módulo."""
    suma = sum(int(c) * p for c, p in zip(prefijo_once, (4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)))
    resto = 11 - (suma % 11)
    return 0 if resto == 11 else (-1 if resto == 10 else resto)


def _dv_ci_oraculo(prefijo_siete: str) -> int:
    """Cédula: pesos (2,9,8,7,6,3,4), cada producto módulo 10, suma módulo 10."""
    total = sum((int(c) * p) % 10 for c, p in zip(prefijo_siete, (2, 9, 8, 7, 6, 3, 4))) % 10
    return ((total - 10) * -1) % 10


def _es_prefijo_valido(prefijo_once: str) -> bool:
    return _dv_oraculo(prefijo_once) >= 0


# ── Generadores (S7: lo único que una iteración de mejora puede tocar) ────────

DIGITOS = "0123456789"
_prefijo_once = st.text(alphabet=DIGITOS, min_size=11, max_size=11)


@st.composite
def _rut_valido(draw):
    prefijo = draw(_prefijo_once.filter(_es_prefijo_valido))
    return prefijo + str(_dv_oraculo(prefijo))


@st.composite
def _como_cero(draw):
    """Textos cuyo contenido numérico es cero: '00', '0,0', '-0', '0.0', '0 0'..."""
    trozos = draw(st.lists(st.text(alphabet="0", min_size=1, max_size=3), min_size=1, max_size=3))
    separadores = draw(
        st.lists(st.sampled_from(["-", ".", ",", " ", "/"]), min_size=len(trozos) - 1, max_size=len(trozos) - 1)
    )
    out = trozos[0]
    for sep, trozo in zip(separadores, trozos[1:]):
        out += sep + trozo
    return out


class TestDigitoVerificadorRut:
    @example("01234567891")  # el valor calculado a mano que el test existente ya fija
    @settings(max_examples=100)
    @given(_prefijo_once)
    def test_sigue_el_algoritmo_de_la_especificacion(self, prefijo):
        assert dv_rut(prefijo) == _dv_oraculo(prefijo)

    @settings(max_examples=100)
    @given(_rut_valido())
    def test_valido_por_construccion_valida(self, rut):
        estado, digitos = validar_rut(rut)
        assert estado in ("valido", "dv_ok_estructura_rara")
        assert digitos == rut
        assert es_rut_valido(rut)

    @settings(max_examples=100)
    @given(_rut_valido(), st.integers(0, 11), st.integers(0, 9))
    def test_toda_sustitucion_de_un_digito_invalida(self, rut, posicion, digito):
        """Garantía algebraica del mod 11 con pesos efectivos: (d'-d)*w no es 0 módulo 11
        salvo d'==d, porque ningún peso efectivo (2..10) es múltiplo de 11."""
        assume(rut[posicion] != str(digito))
        mutado = rut[:posicion] + str(digito) + rut[posicion + 1 :]
        estado, digitos = validar_rut(mutado)
        assert estado == "dv_no_valida"
        assert digitos == mutado

    @settings(max_examples=100)
    @given(_rut_valido(), st.integers(0, 10))
    def test_toda_transposicion_de_adyacentes_invalida(self, rut, i):
        """Pesos efectivos de adyacentes: 4,3,2,9,8,7,6,5,4,3,2 en el prefijo y 10 en el dv:
        dos adyacentes nunca pesan igual módulo 11, y |Δdígito|·|Δpeso| < 66 no alcanza a
        ser múltiplo de 11 con dígitos distintos."""
        assume(rut[i] != rut[i + 1])
        transpuesto = rut[:i] + rut[i + 1] + rut[i] + rut[i + 2 :]
        assert validar_rut(transpuesto)[0] == "dv_no_valida"

    @settings(max_examples=100)
    @given(_rut_valido())
    def test_el_float_de_excel_no_corre_los_digitos(self, rut):
        """La trampa documentada: `12345678919.0` debe volver a `012345678919`. Todo RUT de
        12 dígitos es exacto en float (10^12 < 2^53)."""
        assume(int(rut) > 0)
        assert validar_rut(float(int(rut))) == validar_rut(rut)


class TestNormalizar:
    @settings(max_examples=100)
    @given(
        st.one_of(
            st.integers(),
            st.floats(allow_nan=False, allow_infinity=False),
            st.text(max_size=20),
        ),
        st.sampled_from([8, 12]),
    )
    def test_es_idempotente_sobre_sus_digitos(self, valor, ancho):
        digitos, motivo = normalizar(valor, ancho)
        if digitos is not None:
            assert normalizar(digitos, ancho) == (digitos, None)

    @settings(max_examples=60)
    @given(st.sampled_from([8, 12]), st.integers(1, 6))
    def test_mas_digitos_que_el_ancho_se_rechazan(self, ancho, sobra):
        """El largo exacto del ancho es válido (el zfill existe por el cero inicial comido
        por Excel); un dígito más ya no lo es."""
        extra = "7" * (ancho + sobra)
        digitos, motivo = normalizar(extra, ancho)
        assert digitos is None
        assert motivo == f"mas_de_{ancho}_digitos"


class TestDefectosObservados:
    """Contraejemplos mínimos del probe (L4 del feature doc), con xfail strict."""

    @example("00")
    @example("0.0")
    @example("0,0")
    @settings(max_examples=50)
    @given(_como_cero())
    def test_todo_input_que_es_cero_es_vacio_o_cero(self, valor):
        digitos, motivo = normalizar(valor, 12)
        assert motivo == "vacio_o_cero"
        assert digitos is None

    @example(0.5)
    @settings(max_examples=50)
    @given(
        st.floats(min_value=0.1, max_value=1e11, allow_nan=False, allow_infinity=False).filter(
            lambda v: v != int(v) and "." in repr(v) and "E" not in repr(v).upper()
        )
    )
    def test_un_float_no_entero_no_inventa_digitos(self, valor):
        """O se rechaza con motivo, o los dígitos son los de la parte entera: nunca la
        parte entera pegada a la fracción."""
        digitos, motivo = normalizar(valor, 12)
        assert motivo is not None or digitos == str(int(valor)).zfill(12)

    # Hypothesis exige que @example() cubra TODOS los parámetros de @given cuando
    # hay más de uno; el @example(-12345678919) de un solo argumento posicional
    # rompía con InvalidArgument antes de llegar a ejecutar ningún caso generado
    # (el xfail(strict) lo enmascaraba como "falla esperada" sin haber probado
    # nada real). La propiedad es universal sobre cualquier rut válido negado, así
    # que los 50 casos generados por @given cubren el defecto igual sin un pin.
    # El defecto E3 original (pin de ejemplo único) ya no rompe la API de Hypothesis
    # — ver el comentario arriba de @settings — y el defecto en sí está arreglado en
    # src/uydatos/rut.py (texto que empieza con "-" se rechaza como "negativo").
    @settings(max_examples=50)
    @given(_rut_valido(), st.booleans())
    def test_un_numero_negativo_nunca_valida(self, rut, como_float):
        """El guion es separador de presentación (cédulas «1.234.567-2») y también signo;
        un RUT negativo no puede validar como su valor absoluto."""
        valor = float(-int(rut)) if como_float else -int(rut)
        estado, _ = validar_rut(valor)
        assert estado not in ("valido", "dv_ok_estructura_rara")

    @example(True)
    @example("VERDADERO")
    @settings(max_examples=50)
    @given(
        st.one_of(
            st.booleans(),
            st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ-.,/ ", min_size=1, max_size=12).filter(
                lambda s: "E" in s.upper() and not any(c.isdigit() for c in s)
            ),
        )
    )
    def test_un_texto_sin_digitos_no_es_notacion_cientifica(self, valor):
        """El motivo es parte del contrato: un booleano de planilla (``True`` pasa a
        ``'TRUE'``) o «VERDADERO» no es notación científica; el chequeo de la E corre
        antes del de dígitos. El motivo correcto para un texto sin dígitos es
        `no_numerico`, nunca `notacion_cientifica`."""
        _, motivo = normalizar(valor, 12)
        assert motivo != "notacion_cientifica"


class TestCedula:
    @settings(max_examples=100)
    @given(st.text(alphabet=DIGITOS, min_size=7, max_size=7))
    def test_dv_sigue_el_algoritmo_oficial(self, prefijo):
        assert dv_ci(prefijo) == _dv_ci_oraculo(prefijo)

    @settings(max_examples=50)
    @given(st.text(alphabet=DIGITOS, min_size=7, max_size=7))
    def test_valida_por_construccion(self, prefijo):
        ci = prefijo + str(_dv_ci_oraculo(prefijo))
        assert validar_ci(ci) == ("valido", ci)
        assert es_ci_valida(ci)

    def test_la_debilidad_del_algoritmo_oficial_esta_pineada(self):
        """Control negativo (E4): NO toda sustitución de un dígito invalida una cédula.
        En la posición de peso 6, cambiar el dígito en 5 deja ``(d*6) % 10`` igual.
        Propiedad del algoritmo oficial uruguayo, no un bug del código: si este test
        rompe, alguien cambió el algoritmo de la cédula sin anunciarlo."""
        base = "12345672"  # la cédula de ejemplo del README (en los permitidos de la guarda)
        assert es_ci_valida(base)
        # La mutación se construye por la regla documentada en vez de versionarse como
        # literal: la guarda de privacidad no distingue un número inventado de uno real.
        assert es_ci_valida(base[:4] + str((int(base[4]) - 5) % 10) + base[5:])
