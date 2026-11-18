"""Checkpoints da defuzzificação: resultados analíticos e scikit-fuzzy."""
import numpy as np
import pytest
import skfuzzy as fuzz

from tutor_fuzzy.nucleo import defuzzificacao as d
from tutor_fuzzy.nucleo.pertinencia import trapmf, trimf

Y = np.linspace(0, 10, 10001)


def test_centroide_de_triangulo_e_a_media_dos_vertices():
    mu = trimf(Y, [1, 2, 9])
    assert d.centroide(Y, mu) == pytest.approx((1 + 2 + 9) / 3, abs=1e-3)


def test_centroide_de_conjunto_simetrico_e_o_centro():
    assert d.centroide(Y, trapmf(Y, [2, 4, 6, 8])) == pytest.approx(5.0, abs=1e-9)
    assert d.bissetriz(Y, trapmf(Y, [2, 4, 6, 8])) == pytest.approx(5.0, abs=1e-3)


def test_maximos_de_um_trapezio():
    mu = trapmf(Y, [1, 3, 6, 9])
    assert d.media_dos_maximos(Y, mu) == pytest.approx(4.5, abs=1e-3)
    assert d.menor_dos_maximos(Y, mu) == pytest.approx(3.0, abs=1e-3)
    assert d.maior_dos_maximos(Y, mu) == pytest.approx(6.0, abs=1e-3)


def test_bissetriz_divide_a_area_ao_meio():
    mu = trimf(Y, [0, 0, 10])  # área esquerda de x: 10 - (10-x)^2/10 ... metade em 10 - sqrt(50)
    assert d.bissetriz(Y, mu) == pytest.approx(10 - np.sqrt(50), abs=2e-3)


@pytest.mark.parametrize("nosso, deles", [("centroide", "centroid"), ("bissetriz", "bisector"),
                                          ("mom", "mom"), ("som", "som"), ("lom", "lom")])
def test_igual_scikit_fuzzy(nosso, deles):
    mu = np.fmax(np.minimum(trimf(Y, [0, 2, 5]), 0.7), np.minimum(trapmf(Y, [3, 6, 7, 10]), 0.4))
    assert d.defuzzificar(Y, mu, nosso) == pytest.approx(fuzz.defuzz(Y, mu, deles), abs=2e-3)


def test_conjunto_vazio_gera_erro():
    with pytest.raises(ValueError):
        d.centroide(Y, np.zeros_like(Y))
