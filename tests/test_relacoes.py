"""Checkpoints de relações nebulosas e do exercício de inferência dos slides."""
import numpy as np
import pytest

from tutor_fuzzy.nucleo.relacoes import composicao, inferencia_mamdani_discreta, produto_cartesiano


def test_exercicio_dos_slides_mamdani_discreto():
    """Slides 'Relação e Inferência Nebulosa', exercício:
    A1 = .6/x1 + .1/x2 + .4/x3, A2 = .8/x1 + .3/x2 + .2/x3,
    B1 = .3/y1 + .8/y2, B2 = .7/y1 + .7/y2, A' = .5/x1 + .4/x2 + .8/x3.
    À mão: w1 = max(min(.5,.6), min(.4,.1), min(.8,.4)) = .5
           w2 = max(min(.5,.8), min(.4,.3), min(.8,.2)) = .5
           B'1 = min(.5, B1) = (.3, .5); B'2 = min(.5, B2) = (.5, .5)
           B' = max(B'1, B'2) = (.5, .5)"""
    a1, a2 = [.6, .1, .4], [.8, .3, .2]
    b1, b2 = [.3, .8], [.7, .7]
    res = inferencia_mamdani_discreta([(a1, b1), (a2, b2)], [.5, .4, .8])
    assert res.graus_disparo == pytest.approx([.5, .5])
    np.testing.assert_allclose(res.conclusoes_regras[0], [.3, .5])
    np.testing.assert_allclose(res.conclusoes_regras[1], [.5, .5])
    np.testing.assert_allclose(res.conclusao, [.5, .5])


def test_composicao_max_min_a_mao():
    r = np.array([[0.1, 0.8], [0.6, 0.3]])
    s = np.array([[0.5, 0.9, 0.2], [0.7, 0.4, 1.0]])
    # (1,1): max(min(.1,.5), min(.8,.7)) = .7 ; (2,2): max(min(.6,.9), min(.3,.4)) = .6
    esperado = np.array([[0.7, 0.4, 0.8], [0.5, 0.6, 0.3]])
    np.testing.assert_allclose(composicao(r, s, "max-min"), esperado)


def test_composicao_max_produto_a_mao():
    r = np.array([[0.1, 0.8], [0.6, 0.3]])
    s = np.array([[0.5, 0.9, 0.2], [0.7, 0.4, 1.0]])
    esperado = np.array([[0.56, 0.32, 0.8], [0.3, 0.54, 0.3]])
    np.testing.assert_allclose(composicao(r, s, "max-produto"), esperado)


def test_produto_cartesiano_e_dimensoes():
    r = produto_cartesiano([0.2, 1.0], [0.5, 0.7, 0.1])
    np.testing.assert_allclose(r, [[0.2, 0.2, 0.1], [0.5, 0.7, 0.1]])
    with pytest.raises(ValueError):
        composicao(np.ones((2, 3)), np.ones((2, 2)))
