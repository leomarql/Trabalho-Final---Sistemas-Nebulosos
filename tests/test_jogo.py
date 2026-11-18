"""Checkpoints do jogo Desafio do controlador: metas calibradas, estrelas e dicas."""
import json

import pytest
from streamlit.testing.v1 import AppTest

from tutor_fuzzy.controle.controladores import TABELA_PADRAO
from tutor_fuzzy.jogo import desafio as dj

F1, F2, F3, F4 = dj.FASES


def _fase1(n, z, p):
    t = dj.tabela_inicial(F1)
    for de in dj.TERMOS:
        t[("N", de)], t[("Z", de)], t[("P", de)] = n, z, p
    return t


@pytest.mark.parametrize("n, z, p, esperado", [
    ("FD", "M", "AR", 3), ("FD", "M", "AD", 2), ("FR", "M", "AD", 2),
    ("AD", "M", "FD", 0),   # sinais trocados
    ("FD", "AD", "AR", 0),  # o meio não mantém: o nível não para na referência
])
def test_fase1_so_as_regras_com_o_sinal_certo_ganham_estrelas(n, z, p, esperado):
    assert dj.jogar(F1, _fase1(n, z, p)).estrelas == esperado


def test_fase1_ignora_a_variacao_do_erro():
    r = dj.jogar(F1, _fase1("FD", "M", "AR"))
    assert r.indices["sobressinal_max_pct"] > 50  # a lição da fase: passa do ponto
    assert set(r.uso_regras) == {(e, de) for e in dj.TERMOS for de in dj.TERMOS}


def test_fase2_parte_da_fase1_e_a_tabela_classica_resolve():
    t = dj.tabela_inicial(F2, _fase1("FD", "M", "AR"))
    assert t[("P", "N")] == t[("P", "P")] == "AR"  # coluna do meio copiada
    assert dj.jogar(F2, t).estrelas == 0
    r = dj.jogar(F2, dict(TABELA_PADRAO))
    assert r.estrelas == 3 and r.indices["sobressinal_max_pct"] <= 1


def test_fase3_comeca_perdendo_para_o_pi_e_ajuste_vence():
    t = dj.tabela_inicial(F3, dict(TABELA_PADRAO))
    r = dj.jogar(F3, t, dj.ganhos_iniciais(F3))
    assert r.estrelas == 0 and r.indices["IAE"] > r.indices_pi["IAE"]
    r = dj.jogar(F3, t, {"ke": 4.0, "kd": 10.0, "ks": 0.4, "largura_z": 1.0})
    assert r.estrelas == 3 and r.indices["IAE"] < r.indices_pi["IAE"]


def test_fase4_vazamento():
    t = dict(TABELA_PADRAO)
    assert dj.jogar(F4, t, dict(dj.GANHOS_PADRAO)).estrelas == 1
    assert dj.jogar(F4, t, {"ke": 3.0, "kd": 6.0, "ks": 0.5, "largura_z": 1.0}).estrelas == 3
    # o vazamento atrapalha mesmo: o PI fica pior do que sem vazamento
    sem = dj.Fase(**{**F4.__dict__, "vazamento_desde": None})
    assert dj.jogar(F4, t).indices_pi["IAE"] > dj.jogar(sem, t).indices_pi["IAE"]


def test_estrelas_sao_cumulativas():
    for f in dj.FASES:
        r = dj.jogar(f, dict(TABELA_PADRAO), dict(dj.GANHOS_PADRAO))
        primeira_falha = r.cumpridas.index(False) if False in r.cumpridas else 3
        assert r.estrelas == primeira_falha


def test_dicas():
    r = dj.jogar(F1, _fase1("AD", "M", "FD"))
    assert "abrir" in dj.dica(F1, r, _fase1("AD", "M", "FD"))
    t2 = dj.tabela_inicial(F2)
    assert "passa do ponto" in dj.dica(F2, dj.jogar(F2, t2), t2)
    t3, g3 = dict(TABELA_PADRAO), dj.ganhos_iniciais(F3)
    assert "PI" in dj.dica(F3, dj.jogar(F3, t3, g3), t3, g3)


def test_dados_para_ia_sao_serializaveis():
    t = dict(TABELA_PADRAO)
    r = dj.jogar(F3, t, dj.ganhos_iniciais(F3))
    d = dj.dados_para_ia(F3, r, t, dj.ganhos_iniciais(F3))
    json.dumps(d, ensure_ascii=False)
    assert d["indices_do_PI"]["IAE"] == round(r.indices_pi["IAE"], 3) and len(d["regras"]) == 9


def test_pagina_do_jogo_fase1_e_libera_a_fase2():
    at = AppTest.from_file("../paginas/jogo.py", default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    testar = next(b for b in at.button if b.label.startswith("▶"))
    assert testar.disabled  # regras em branco
    at.selectbox(key="jogo_1_PZ").set_value("AR")
    at.selectbox(key="jogo_1_ZZ").set_value("M")
    at.selectbox(key="jogo_1_NZ").set_value("FD").run()
    next(b for b in at.button if b.label.startswith("▶")).click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["jogo"]["melhor"][1] == 3
    assert at.radio(key="jogo_fase").options == ["Fase 1 ⭐⭐⭐", "Fase 2 ☆☆☆"]
    at.radio(key="jogo_fase").set_value(2).run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.selectbox(key="jogo_2_PN").value == "AR"  # partiu da fase 1
