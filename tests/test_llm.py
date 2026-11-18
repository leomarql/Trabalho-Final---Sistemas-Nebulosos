"""Camada de LLM: modo offline, prompts e fábrica de provedores (sem chamadas de rede)."""
import pytest

from tutor_fuzzy.explicacao import numeros_sem_respaldo
from tutor_fuzzy.llm import prompts
from tutor_fuzzy.llm.conhecimento import BASE, buscar
from tutor_fuzzy.llm.provedores import ProvedorClaude, ProvedorOffline, criar
from tutor_fuzzy.nucleo import exemplos as ex


@pytest.mark.parametrize("pergunta, titulo", [
    ("o que é uma t-norma?", "t-normas (interseção)"),
    ("qual a diferença entre mamdani e sugeno", "Mamdani x Sugeno"),
    ("como funciona o centroide", "Defuzzificação"),
    ("o que é alfa-corte", "Suporte, núcleo, altura e α-corte"),
    ("fuzzy é probabilidade?", "Nebuloso x probabilidade"),
    ("o que é um controlador PD nebuloso", "Controle nebuloso"),
])
def test_busca_na_base(pergunta, titulo):
    assert buscar(pergunta)[0].titulo == titulo


def test_offline_responde_sem_rede():
    p = ProvedorOffline()
    txt = p.texto("", [{"role": "user", "content": "O que é uma s-norma?"}])
    assert "s-norma" in txt and "Fonte" in txt
    assert "Não encontrei" in p.texto("", [{"role": "user", "content": "receita de bolo"}])


def test_base_nao_tem_verbete_vazio():
    for v in BASE:
        assert v.titulo and v.texto and v.fonte and v.palavras


def test_prompt_de_explicacao_leva_o_calculo():
    d = ex.gorjeta().inferir({"comida": 6.5, "serviço": 9.8}).para_dict()
    p = prompts.pedido_explicacao(d)
    assert "<calculo>" in p and "0.96" in p and "Gorjeta" in p
    assert "somente os números" in prompts.sistema("avançado")


def test_verificador_aceita_numeros_do_material():
    v = buscar("aplicações reais")[0]
    assert numeros_sem_respaldo("O metrô de Sendai usa controle nebuloso desde 1987.", [v.texto]) == []
    assert numeros_sem_respaldo("O metrô de Sendai usa controle nebuloso desde 1985.", [v.texto]) == ["1985"]


def test_fabrica_de_provedores():
    assert isinstance(criar("offline"), ProvedorOffline)
    c = criar("claude", chave="x", modelo="claude-opus-5-5")
    assert isinstance(c, ProvedorClaude) and c.modelo == "claude-opus-5-5"
    with pytest.raises(ValueError):
        criar("inexistente")


def test_offline_ignora_o_material_anexado():
    from tutor_fuzzy.llm.conhecimento import buscar as b
    q = "Qual a diferença entre Mamdani e Sugeno?"
    msg = prompts.pergunta_com_contexto(q, b(q), None)
    assert ProvedorOffline().texto("", [{"role": "user", "content": msg}]).startswith("**Mamdani x Sugeno**")
