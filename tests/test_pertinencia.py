"""Checkpoints das funções de pertinência: valores calculados à mão e
comparação com uma implementação independente (scikit-fuzzy)."""
import numpy as np
import pytest
import skfuzzy as fuzz

from tutor_fuzzy.nucleo.pertinencia import (FuncaoPertinencia, gaussmf, gbellmf, sigmf,
                                            singleton, trapmf, trimf)

X = np.linspace(-2, 12, 2801)


@pytest.mark.parametrize("x, esperado", [(3, 0), (3.5, 0.5), (4, 1), (4.5, 0.5), (5, 0), (7, 0)])
def test_trimf_valores_a_mao(x, esperado):
    # slide: trimf(x, [3 4 5])
    assert trimf(x, [3, 4, 5]) == pytest.approx(esperado)


@pytest.mark.parametrize("x, esperado", [(2, 0), (2.5, 0.5), (3, 1), (7, 1), (8, 0.5), (9, 0)])
def test_trapmf_valores_a_mao(x, esperado):
    # slide: trapmf(x, [2 3 7 9])
    assert trapmf(x, [2, 3, 7, 9]) == pytest.approx(esperado)


def test_gauss_sino_sigmoide_valores_a_mao():
    assert gaussmf(5, [2, 5]) == pytest.approx(1.0)
    assert gaussmf(7, [2, 5]) == pytest.approx(np.exp(-0.5))     # um sigma do centro
    assert gbellmf(5, [2, 4, 5]) == pytest.approx(1.0)
    assert gbellmf(7, [2, 4, 5]) == pytest.approx(0.5)            # x = c + a dá 0,5
    assert gbellmf(3, [2, 4, 5]) == pytest.approx(0.5)
    assert sigmf(5, [2, 5]) == pytest.approx(0.5)                 # x = c dá 0,5
    assert sigmf(6, [2, 5]) == pytest.approx(1 / (1 + np.exp(-2)))


@pytest.mark.parametrize("p", [[3, 4, 5], [2, 4, 7], [1, 4, 9], [0, 0, 5], [5, 10, 10]])
def test_trimf_igual_scikit_fuzzy(p):
    np.testing.assert_allclose(trimf(X, p), fuzz.trimf(X, p), atol=1e-12)


@pytest.mark.parametrize("p", [[2, 3, 7, 9], [3, 4, 6, 8], [0, 0, 2, 6], [4, 8, 10, 10]])
def test_trapmf_igual_scikit_fuzzy(p):
    np.testing.assert_allclose(trapmf(X, p), fuzz.trapmf(X, p), atol=1e-12)


@pytest.mark.parametrize("sigma, c", [(0.5, 5), (1, 5), (2, 5), (3, 5), (1, 2)])
def test_gaussmf_igual_scikit_fuzzy(sigma, c):
    np.testing.assert_allclose(gaussmf(X, [sigma, c]), fuzz.gaussmf(X, c, sigma), atol=1e-12)


@pytest.mark.parametrize("a, b, c", [(1, 2, 5), (2, 4, 5), (3, 6, 5), (2, 1, 5), (2, 8, 5)])
def test_gbellmf_igual_scikit_fuzzy(a, b, c):
    np.testing.assert_allclose(gbellmf(X, [a, b, c]), fuzz.gbellmf(X, a, b, c), atol=1e-12)


@pytest.mark.parametrize("a, c", [(-1, 5), (-3, 5), (4, 5), (8, 5), (5, 2)])
def test_sigmf_igual_scikit_fuzzy(a, c):
    # no scikit-fuzzy a ordem é sigmf(x, centro, inclinação)
    np.testing.assert_allclose(sigmf(X, [a, c]), fuzz.sigmf(X, c, a), atol=1e-12)


def test_singleton():
    np.testing.assert_array_equal(singleton([1, 2, 3], [2]), [0, 1, 0])


def test_valores_ficam_em_0_1():
    for tipo, p in [("trimf", [0, 5, 10]), ("trapmf", [0, 2, 4, 10]), ("gaussmf", [1, 5]),
                    ("gbellmf", [2, 3, 5]), ("sigmf", [3, 5])]:
        mu = FuncaoPertinencia(tipo, p)(X)
        assert mu.min() >= 0 and mu.max() <= 1


@pytest.mark.parametrize("tipo, params", [
    ("trimf", [5, 4, 3]), ("trapmf", [1, 3, 2, 4]), ("gaussmf", [0, 1]),
    ("gbellmf", [0, 1, 1]), ("trimf", [1, 2]), ("inexistente", [1])])
def test_parametros_invalidos_sao_rejeitados(tipo, params):
    with pytest.raises(ValueError):
        FuncaoPertinencia(tipo, params)
