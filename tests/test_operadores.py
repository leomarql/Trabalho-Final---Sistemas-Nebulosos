"""Checkpoints dos operadores: axiomas dos slides (t1-t4, s1-s4, n1-n2),
leis de De Morgan e valores calculados à mão."""
import itertools

import numpy as np
import pytest

from tutor_fuzzy.nucleo import operadores as op

G = np.round(np.linspace(0, 1, 11), 10)
A, B, C = (g.ravel() for g in np.meshgrid(G, G, G, indexing="ij"))


@pytest.mark.parametrize("nome", list(op.T_NORMAS))
def test_axiomas_t_norma(nome):
    t = op.t_norma(nome)
    np.testing.assert_allclose(t(G, 1.0), G)                       # t1: T(a,1) = a
    assert t(0.0, 0.0) == 0
    np.testing.assert_allclose(t(A, B), t(B, A))                   # t2: comutativa
    np.testing.assert_allclose(t(t(A, B), C), t(A, t(B, C)), atol=1e-12)  # t4: associativa
    # t3: monótona: a <= c implica T(a,b) <= T(c,b)
    m = A <= C
    assert np.all(t(A[m], B[m]) <= t(C[m], B[m]) + 1e-12)


@pytest.mark.parametrize("nome", list(op.S_NORMAS))
def test_axiomas_s_norma(nome):
    s = op.s_norma(nome)
    np.testing.assert_allclose(s(G, 0.0), G)                       # s1: S(a,0) = a
    assert s(1.0, 1.0) == 1
    np.testing.assert_allclose(s(A, B), s(B, A))
    np.testing.assert_allclose(s(s(A, B), C), s(A, s(B, C)), atol=1e-12)
    m = A <= C
    assert np.all(s(A[m], B[m]) <= s(C[m], B[m]) + 1e-12)


@pytest.mark.parametrize("t_nome, s_nome", list(op.DUAIS.items()))
def test_de_morgan_com_complemento_de_zadeh(t_nome, s_nome):
    t, s, n = op.t_norma(t_nome), op.s_norma(s_nome), op.complemento_zadeh
    np.testing.assert_allclose(n(t(A, B)), s(n(A), n(B)), atol=1e-12)
    np.testing.assert_allclose(n(s(A, B)), t(n(A), n(B)), atol=1e-12)


def test_ordem_entre_normas():
    # drástico <= limitado <= produto <= mínimo  e  máximo <= prob <= limitada <= drástica
    ts = [op.t_produto_drastico, op.t_produto_limitado, op.t_produto, op.t_minimo]
    ss = [op.s_maximo, op.s_soma_probabilistica, op.s_soma_limitada, op.s_soma_drastica]
    for f, g in itertools.pairwise(ts):
        assert np.all(f(A, B) <= g(A, B) + 1e-12)
    for f, g in itertools.pairwise(ss):
        assert np.all(f(A, B) <= g(A, B) + 1e-12)


def test_valores_a_mao():
    a, b = 0.7, 0.4
    assert op.t_minimo(a, b) == pytest.approx(0.4)
    assert op.t_produto(a, b) == pytest.approx(0.28)
    assert op.t_produto_limitado(a, b) == pytest.approx(0.1)
    assert op.t_produto_drastico(a, b) == 0
    assert op.t_produto_drastico(1.0, b) == pytest.approx(0.4)
    assert op.s_maximo(a, b) == pytest.approx(0.7)
    assert op.s_soma_probabilistica(a, b) == pytest.approx(0.82)
    assert op.s_soma_limitada(a, b) == pytest.approx(1.0)
    assert op.s_soma_drastica(a, b) == 1
    assert op.s_soma_drastica(0.0, b) == pytest.approx(0.4)


@pytest.mark.parametrize("f", [lambda a: op.complemento_sugeno(a, 2.0),
                               lambda a: op.complemento_sugeno(a, -0.5),
                               lambda a: op.complemento_yager(a, 2.0),
                               lambda a: op.complemento_yager(a, 0.5),
                               op.complemento_zadeh])
def test_axiomas_complemento(f):
    assert f(0.0) == pytest.approx(1.0) and f(1.0) == pytest.approx(0.0)   # n1
    assert np.all(np.diff(f(G)) <= 1e-12)                                    # n2: não crescente
    np.testing.assert_allclose(f(f(G)), G, atol=1e-9)                        # n4: involutivo


def test_complementos_valores_a_mao():
    assert op.complemento_sugeno(0.5, 2.0) == pytest.approx(0.25)
    assert op.complemento_yager(0.6, 2.0) == pytest.approx(0.8)
    with pytest.raises(ValueError):
        op.complemento_sugeno(0.5, -1.0)


def test_propriedades_de_conjunto():
    x = np.linspace(0, 10, 101)
    mu = np.clip(np.minimum((x - 2) / 2, (8 - x) / 2), 0, 1)  # trapézio [2 4 6 8]
    assert op.altura(mu) == pytest.approx(1.0) and op.eh_normal(mu)
    assert op.intervalos(op.suporte(x, mu), 0.1) == [(pytest.approx(2.1), pytest.approx(7.9))]
    assert op.intervalos(op.nucleo(x, mu), 0.1) == [(pytest.approx(4.0), pytest.approx(6.0))]
    corte = op.intervalos(op.alfa_corte(x, mu, 0.5), 0.1)
    assert corte == [(pytest.approx(3.0), pytest.approx(7.0))]
    assert op.eh_convexo(mu)
    dois_picos = np.exp(-(x - 2) ** 2) + np.exp(-(x - 8) ** 2)
    assert not op.eh_convexo(dois_picos)


def test_modificadores():
    assert op.muito(0.8) == pytest.approx(0.64)
    assert op.mais_ou_menos(0.64) == pytest.approx(0.8)
    assert op.intensificacao(0.25) == pytest.approx(0.125)
    assert op.intensificacao(0.75) == pytest.approx(0.875)
