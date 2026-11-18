"""Gerador de exemplos: validação do JSON, ciclo de correção e modelos offline."""
import json

import pytest

from tutor_fuzzy.llm.gerador import MODELOS_OFFLINE, extrair_json, gerar, gerar_offline, validar
from tutor_fuzzy.llm.provedores import Provedor, ProvedorOffline


@pytest.mark.parametrize("nome", list(MODELOS_OFFLINE))
def test_modelos_offline_sao_validos(nome):
    dados = json.loads(json.dumps({k: v for k, v in MODELOS_OFFLINE[nome].items() if k != "palavras"}))
    s = validar(dados)
    r = s.inferir(dados["valores_exemplo"])
    assert r.saida == r.saida  # não é NaN
    # toda regra é alcançável: dispara em algum ponto do universo
    import itertools
    import numpy as np
    grades = [np.linspace(v.minimo, v.maximo, 21) for v in s.entradas]
    disparou = set()
    for ponto in itertools.product(*grades):
        res = s.inferir({v.nome: x for v, x in zip(s.entradas, ponto)})
        disparou |= {a.indice for a in res.ativacoes if a.grau_disparo > 0}
    assert disparou == set(range(1, len(s.regras) + 1))


def test_offline_escolhe_pelo_tema():
    assert gerar_offline("controle de irrigação de uma estufa").dados["nome"] == "Irrigação"
    assert gerar_offline("freio de um carro").dados["nome"] == "Frenagem automática"
    assert gerar_offline("análise de crédito", "sugeno").dados["nome"] == "Limite de crédito"
    assert gerar(ProvedorOffline(), "qualquer coisa").offline


def test_extrair_json():
    assert extrair_json('texto\n```json\n{"a": 1}\n```\nfim') == {"a": 1}
    assert extrair_json('{"a": {"b": 2}}') == {"a": {"b": 2}}
    with pytest.raises(ValueError):
        extrair_json("sem json")


class _Falso(Provedor):
    """Simula um LLM que erra na primeira tentativa e corrige na segunda."""
    nome = "falso"

    def __init__(self):
        self.pedidos = []

    def responder(self, sistema, mensagens, max_tokens=2000):
        self.pedidos.append(mensagens)
        d = json.loads(json.dumps({k: v for k, v in MODELOS_OFFLINE["frenagem"].items()
                                   if k != "palavras"}))
        if len(self.pedidos) == 1:
            d["entradas"][0]["termos"][0]["params"] = [40, 15, 0, 0]  # ordem errada
            d["regras"][0]["entao"] = "fortíssima"                    # termo inexistente
        yield "```json\n" + json.dumps(d, ensure_ascii=False) + "\n```"


def test_ciclo_de_correcao_devolve_os_erros_ao_modelo():
    falso = _Falso()
    res = gerar(falso, "freio", "mamdani")
    assert res.ok and len(res.tentativas) == 2
    assert res.tentativas[0]["problemas"]
    feedback = falso.pedidos[1][-1]["content"]
    assert "rejeitou" in feedback and "trapmf" in feedback
