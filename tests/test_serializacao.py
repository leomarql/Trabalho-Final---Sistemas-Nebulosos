import json

import pytest

from tutor_fuzzy.nucleo import exemplos as ex
from tutor_fuzzy.nucleo.serializacao import ErroValidacao, sistema_de_dict, sistema_para_dict


@pytest.mark.parametrize("fab", [ex.gorjeta, ex.climatizacao, ex.climatizacao_sugeno, ex.sugeno_didatico])
def test_ida_e_volta_preserva_o_resultado(fab):
    s = fab()
    d = json.loads(json.dumps(sistema_para_dict(s), ensure_ascii=False))
    s2 = sistema_de_dict(d)
    valores = {v.nome: v.minimo + 0.37 * (v.maximo - v.minimo) for v in s.entradas}
    assert s2.inferir(valores).saida == pytest.approx(s.inferir(valores).saida)


def test_erros_sao_listados_em_portugues():
    d = sistema_para_dict(ex.gorjeta())
    d["entradas"][0]["termos"][0]["params"] = [5, 0, 0]       # a > b
    d["regras"][1]["entao"] = "enorme"                         # termo inexistente
    with pytest.raises(ErroValidacao) as e:
        sistema_de_dict(d)
    assert any("trimf exige" in p for p in e.value.problemas)


def test_termo_inexistente_na_regra():
    d = sistema_para_dict(ex.gorjeta())
    d["regras"][1]["entao"] = "enorme"
    with pytest.raises(ErroValidacao, match="enorme"):
        sistema_de_dict(d)


@pytest.mark.parametrize("d", [{}, {"tipo": "tsukamoto"}, [], {"entradas": [{"nome": "x"}]}])
def test_dicionarios_malformados(d):
    with pytest.raises(ErroValidacao):
        sistema_de_dict(d)
