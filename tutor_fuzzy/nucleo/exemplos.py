"""Sistemas de exemplo usados na interface e nos testes."""
from __future__ import annotations

import numpy as np

from .pertinencia import FuncaoPertinencia as MF
from .sistemas import SistemaMamdani, SistemaSugeno
from .variaveis import Antecedente as A
from .variaveis import Regra, Termo, VariavelLinguistica


def _var(nome, mn, mx, termos, unidade=""):
    return VariavelLinguistica(nome, mn, mx, [Termo(n, MF(t, p)) for n, t, p in termos], unidade)


# ---------------------------------------------------------------------------
def gorjeta(**cfg) -> SistemaMamdani:
    """O problema clássico da gorjeta (o mesmo do tutorial do scikit-fuzzy),
    com nomes em português. Serve de checkpoint contra o scikit-fuzzy."""
    comida = _var("comida", 0, 10, [("ruim", "trimf", [0, 0, 5]),
                                     ("média", "trimf", [0, 5, 10]),
                                     ("boa", "trimf", [5, 10, 10])], "nota")
    servico = _var("serviço", 0, 10, [("ruim", "trimf", [0, 0, 5]),
                                       ("médio", "trimf", [0, 5, 10]),
                                       ("bom", "trimf", [5, 10, 10])], "nota")
    gorj = _var("gorjeta", 0, 25, [("baixa", "trimf", [0, 0, 13]),
                                    ("média", "trimf", [0, 13, 25]),
                                    ("alta", "trimf", [13, 25, 25])], "%")
    regras = [
        Regra([A("comida", "ruim"), A("serviço", "ruim")], "baixa", "ou"),
        Regra([A("serviço", "médio")], "média"),
        Regra([A("serviço", "bom"), A("comida", "boa")], "alta", "ou"),
    ]
    return SistemaMamdani("Gorjeta", [comida, servico], gorj, regras,
                          descricao="Quanto deixar de gorjeta a partir da comida e do serviço.",
                          **cfg)


# ---------------------------------------------------------------------------
def _vars_clima():
    temp = _var("temperatura", 10, 40, [("fria", "trapmf", [10, 10, 16, 22]),
                                         ("agradável", "trimf", [18, 23, 28]),
                                         ("quente", "trapmf", [24, 30, 40, 40])], "°C")
    umid = _var("umidade", 0, 100, [("seca", "trapmf", [0, 0, 30, 50]),
                                     ("normal", "trimf", [30, 50, 70]),
                                     ("úmida", "trapmf", [50, 70, 100, 100])], "%")
    return temp, umid


def climatizacao(**cfg) -> SistemaMamdani:
    """Potência de um ar-condicionado a partir da temperatura e da umidade."""
    temp, umid = _vars_clima()
    pot = _var("potência", 0, 100, [("desligada", "trimf", [0, 0, 20]),
                                     ("baixa", "trimf", [10, 30, 50]),
                                     ("média", "trimf", [35, 55, 75]),
                                     ("alta", "trapmf", [65, 85, 100, 100])], "%")
    regras = [
        Regra([A("temperatura", "fria")], "desligada"),
        Regra([A("temperatura", "agradável"), A("umidade", "seca")], "desligada"),
        Regra([A("temperatura", "agradável"), A("umidade", "normal")], "baixa"),
        Regra([A("temperatura", "agradável"), A("umidade", "úmida")], "média"),
        Regra([A("temperatura", "quente"), A("umidade", "seca")], "média"),
        Regra([A("temperatura", "quente"), A("umidade", "seca", negado=True)], "alta"),
    ]
    return SistemaMamdani("Climatização", [temp, umid], pot, regras,
                          descricao="Potência do ar-condicionado conforme o calor e a umidade.",
                          **cfg)


def climatizacao_sugeno(**cfg) -> SistemaSugeno:
    """Mesmo problema com consequentes de Sugeno de 1ª ordem."""
    temp, umid = _vars_clima()
    regras = [
        Regra([A("temperatura", "fria")], {"const": 0.0}),
        Regra([A("temperatura", "agradável"), A("umidade", "seca")], {"const": 5.0}),
        Regra([A("temperatura", "agradável"), A("umidade", "normal")],
              {"const": -40.0, "temperatura": 3.0}),
        Regra([A("temperatura", "agradável"), A("umidade", "úmida")],
              {"const": -30.0, "temperatura": 3.0, "umidade": 0.5}),
        Regra([A("temperatura", "quente"), A("umidade", "seca")],
              {"const": -20.0, "temperatura": 2.5}),
        Regra([A("temperatura", "quente"), A("umidade", "seca", negado=True)],
              {"const": 10.0, "temperatura": 2.0, "umidade": 0.2}),
    ]
    return SistemaSugeno("Climatização (Sugeno)", [temp, umid], regras, "potência",
                         descricao="Cada regra calcula a potência por uma função linear das entradas.",
                         **cfg)


# ---------------------------------------------------------------------------
TERMOS_EC3 = ["NG", "NM", "NP", "ZE", "PP", "PM", "PG"]


def controlador_ec3(n_pontos: int = 401, **cfg) -> SistemaMamdani:
    """Controlador do Exercício Computacional 3: 7 triângulos no erro e na saída,
    universo normalizado [-1, 1], regra i: se e é T_i então saída é T_i,
    inferência max-min e centroide. A entrada deve ser limitada a [-1, 1]."""
    centros = np.linspace(-1, 1, 7)
    d = centros[1] - centros[0]
    termos = [(t, "trimf", [c - d, c, c + d]) for t, c in zip(TERMOS_EC3, centros)]
    erro = _var("erro", -1, 1, termos)
    saida = _var("ação", -1, 1, termos)
    regras = [Regra([A("erro", t)], t) for t in TERMOS_EC3]
    return SistemaMamdani("Controlador do EC3", [erro], saida, regras, n_pontos=n_pontos,
                          descricao="Controlador nebuloso de uma entrada (erro normalizado).",
                          **cfg)


# ---------------------------------------------------------------------------
def sugeno_didatico(**cfg) -> SistemaSugeno:
    """Duas regras de 1ª ordem, fáceis de conferir à mão."""
    x = _var("x", 0, 10, [("pequeno", "trapmf", [0, 0, 2, 6]),
                           ("grande", "trapmf", [4, 8, 10, 10])])
    regras = [Regra([A("x", "pequeno")], {"const": 1.0, "x": 0.5}),
              Regra([A("x", "grande")], {"const": -3.0, "x": 2.0})]
    return SistemaSugeno("Sugeno didático", [x], regras, "y", **cfg)


EXEMPLOS_MAMDANI = {
    "Gorjeta": gorjeta,
    "Climatização": climatizacao,
    "Controlador do EC3": controlador_ec3,
}

EXEMPLOS_SUGENO = {
    "Climatização (Sugeno)": climatizacao_sugeno,
    "Sugeno didático": sugeno_didatico,
}
