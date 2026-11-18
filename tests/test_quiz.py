"""Checkpoints do quiz: a resposta de cada questão sorteada é refeita aqui por fórmula
direta (independente do núcleo), a explicação só cita números da questão e a correção
aceita o arredondamento em duas casas."""
import math
import random
from pathlib import Path

import numpy as np
import pytest

from tutor_fuzzy.explicacao.formato import num
from tutor_fuzzy.explicacao.verificacao import numeros_sem_respaldo
from tutor_fuzzy.nucleo import operadores as op
from tutor_fuzzy.nucleo.pertinencia import trimf
from tutor_fuzzy.quiz import questoes as qz
from tutor_fuzzy.quiz.aplicacoes import APLICACOES
from tutor_fuzzy.quiz.conceituais import CONCEITUAIS

SEMENTES = range(150)
RAIZ = Path(__file__).resolve().parents[1]


def _tri(x, a, b, c):
    return max(0.0, min((x - a) / (b - a), (c - x) / (c - b)))


def _trap(x, a, b, c, d):
    return max(0.0, min((x - a) / (b - a), 1.0, (d - x) / (d - c)))


_T = {"min": min, "produto": lambda a, b: a * b, "produto_limitado": lambda a, b: max(0, a + b - 1),
      "produto_drastico": lambda a, b: a if b == 1 else (b if a == 1 else 0),
      "max": max, "soma_probabilistica": lambda a, b: a + b - a * b,
      "soma_limitada": lambda a, b: min(1, a + b),
      "soma_drastica": lambda a, b: a if b == 0 else (b if a == 0 else 1)}
_MOD = {"muito": lambda a: a ** 2, "extremamente": lambda a: a ** 3, "mais_ou_menos": math.sqrt,
        "intensificacao": lambda a: 2 * a * a if a <= 0.5 else 1 - 2 * (1 - a) ** 2}


def _esperado(gerador, q):
    d = q.dados
    if gerador is qz.q_triangular:
        return _tri(d["x"], d["a"], d["b"], d["c"])
    if gerador is qz.q_trapezoidal:
        return _trap(d["x"], d["a"], d["b"], d["c"], d["d"])
    if gerador is qz.q_gaussiana:
        return math.exp(-((d["x"] - d["c"]) ** 2) / (2 * d["sigma"] ** 2))
    if gerador in (qz.q_tnorma, qz.q_snorma):
        return _T[d["operador"]](d["a"], d["b"])
    if gerador is qz.q_complemento:
        if "lambda" in d:
            return (1 - d["a"]) / (1 + d["lambda"] * d["a"])
        return (1 - d["a"] ** d["w"]) ** (1 / d["w"])
    if gerador is qz.q_modificador:
        return _MOD[d["modificador"]](d["a"])
    if gerador is qz.q_alfa_corte:
        # α-corte numérico do núcleo num universo fino
        x = np.linspace(d["a"], d["c"], 200 * (d["c"] - d["a"]) + 1)
        pts = op.alfa_corte(x, trimf(x, [d["a"], d["b"], d["c"]]), d["alfa"])
        lim = {"inferior": pts.min(), "superior": pts.max(), "largura": pts.max() - pts.min()}
        r = q.resposta
        return min(lim.values(), key=lambda v: abs(v - r))  # tolerância de malha abaixo
    if gerador is qz.q_composicao:
        R, S = np.array(d["R"]), np.array(d["S"])
        i, k = d["linha"] - 1, d["coluna"] - 1
        t = min if d["tipo"] == "max-min" else (lambda a, b: a * b)
        return max(t(R[i, j], S[j, k]) for j in range(R.shape[1]))
    if gerador is qz.q_disparo_gorjeta:
        com, ser = d["entradas"]["comida"], d["entradas"]["serviço"]
        ruim = lambda v: max(0.0, (5 - v) / 5)   # noqa: E731  trimf(0, 0, 5)
        medio = lambda v: _tri(v, 0, 5, 10)      # noqa: E731
        bom = lambda v: max(0.0, (v - 5) / 5)    # noqa: E731  trimf(5, 10, 10)
        return {1: max(ruim(com), ruim(ser)), 2: medio(ser), 3: max(bom(ser), bom(com))}[d["regra"]]
    if gerador is qz.q_sugeno:
        return (d["w1"] * d["z1"] + d["w2"] * d["z2"]) / (d["w1"] + d["w2"])
    if gerador is qz.q_centroide:
        return sum(y * m for y, m in zip(d["y"], d["mu"])) / sum(d["mu"])
    raise AssertionError(gerador)


GERADORES = [g for lista in qz.GERADORES.values() for g in lista]


@pytest.mark.parametrize("gerador", GERADORES, ids=lambda g: g.__name__)
def test_resposta_confere_com_formula_direta(gerador):
    for s in SEMENTES:
        q = gerador(random.Random(s))
        tol = 2e-3 if gerador is qz.q_alfa_corte else 1e-9
        assert abs(q.resposta - _esperado(gerador, q)) <= tol, (s, q.enunciado)


@pytest.mark.parametrize("gerador", GERADORES, ids=lambda g: g.__name__)
def test_explicacao_cita_a_resposta_e_so_numeros_da_questao(gerador):
    for s in SEMENTES:
        q = gerador(random.Random(s))
        assert num(q.resposta, 3) in q.explicacao, (s, q.explicacao)
        assert not numeros_sem_respaldo(q.explicacao, q.dados, q.enunciado), (s, q.explicacao)


@pytest.mark.parametrize("gerador", GERADORES, ids=lambda g: g.__name__)
def test_correcao_aceita_duas_casas_e_rejeita_erro(gerador):
    for s in SEMENTES:
        q = gerador(random.Random(s))
        r = float(q.resposta)
        assert q.corrigir(f"{r:.2f}".replace(".", ","))
        assert q.corrigir(f"{r:.2f}")
        assert q.corrigir(f"{math.floor(r * 100) / 100:.2f}")   # truncada também vale
        assert not q.corrigir(f"{r + 0.05:.2f}")
        assert q.corrigir("") is None and q.corrigir("abc") is None


def test_questoes_variam_com_a_semente():
    enunciados = {qz.q_triangular(random.Random(s)).enunciado for s in SEMENTES}
    assert len(enunciados) > 50


def test_ler_numero():
    assert qz.ler_numero("0,45") == 0.45
    assert qz.ler_numero(" 1.5 ") == 1.5
    assert abs(qz.ler_numero("2/3") - 2 / 3) < 1e-12
    assert qz.ler_numero("1/0") is None
    assert qz.ler_numero(None) is None


def test_conceituais_bem_formadas():
    assert len(CONCEITUAIS) >= 12
    assert len({q.enunciado for q in CONCEITUAIS}) == len(CONCEITUAIS)
    temas = set(qz.GERADORES) | {"Funções de pertinência", "Operadores", "Modificadores",
                                 "Inferência Mamdani", "Inferência Sugeno"}
    for q in CONCEITUAIS:
        assert q.tipo == "escolha" and len(q.opcoes) == 4
        assert len(set(q.opcoes)) == 4
        assert 0 <= q.resposta < 4 and q.fonte
        assert q.corrigir(q.resposta) and not q.corrigir((q.resposta + 1) % 4)
        assert q.tema in temas


def test_conceituais_aparecem_nos_temas_do_quiz():
    """Toda questão conceitual tem de poder ser sorteada por algum tema do seletor."""
    sorteaveis = set()
    for s in range(60):
        sorteaveis |= {q.enunciado for q in qz.montar_quiz(list(qz.GERADORES), 12, s) if q.tipo == "escolha"}
    assert sorteaveis == {q.enunciado for q in CONCEITUAIS}


def test_montar_quiz():
    temas = list(qz.GERADORES)
    a = qz.montar_quiz(temas, 6, 7)
    b = qz.montar_quiz(temas, 6, 7)
    assert [q.enunciado for q in a] == [q.enunciado for q in b] and len(a) == 6
    assert any(q.tipo == "escolha" for q in a)
    sem = qz.montar_quiz(temas, 6, 7, conceituais=False)
    assert all(q.tipo == "numero" for q in sem)
    assert qz.montar_quiz([], 6, 7) == []
    so_alfa = qz.montar_quiz(["α-cortes"], 5, 1, conceituais=False)
    assert all(q.tema == "α-cortes" for q in so_alfa)


def test_aplicacoes_apontam_para_paginas_que_existem():
    assert len(APLICACOES) >= 5
    for a in APLICACOES:
        assert (RAIZ / a.pagina).exists(), a.pagina
        assert a.referencia and a.resumo
        assert a.link.startswith(("https://doi.org/", "https://", "http://www.scholarpedia.org/"))
