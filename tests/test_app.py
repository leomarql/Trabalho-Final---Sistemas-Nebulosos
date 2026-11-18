"""Testes de fumaça da interface: cada página roda sem exceção em todos os exemplos."""
import pytest
from streamlit.testing.v1 import AppTest

PAGINAS = ["../app.py", "../paginas/conjuntos.py", "../paginas/inferencia.py", "../paginas/controle.py", "../paginas/tutor.py", "../paginas/gerador.py"]


@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_abre(pagina):
    at = AppTest.from_file(pagina, default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("modelo, exemplos", [
    ("Mamdani", ["Gorjeta", "Climatização", "Controlador do EC3"]),
    ("Sugeno", ["Climatização (Sugeno)", "Sugeno didático"])])
def test_inferencia_em_todos_os_exemplos(modelo, exemplos):
    at = AppTest.from_file(PAGINAS[2], default_timeout=60).run()
    at.radio[0].set_value(modelo).run()
    for nome in exemplos:
        at.selectbox[0].set_value(nome).run()
        assert not at.exception, (nome, [e.value for e in at.exception])
        assert not at.error, (nome, [e.value for e in at.error])  # verificador de números


def test_simulador_nos_dois_processos():
    at = AppTest.from_file(PAGINAS[3], default_timeout=60).run()
    assert not at.exception
    at.radio[0].set_value("Processo do EC3").run()
    assert not at.exception, [e.value for e in at.exception]
    at.radio[1].set_value("P").run()
    assert not at.exception, [e.value for e in at.exception]


def test_tutor_offline_responde():
    at = AppTest.from_file(PAGINAS[4], default_timeout=60).run()
    at.chat_input[0].set_value("O que é uma t-norma?").run()
    assert not at.exception, [e.value for e in at.exception]
    textos = " ".join(m.value for m in at.markdown)
    assert "t-norma" in textos


def test_gerador_offline():
    at = AppTest.from_file(PAGINAS[5], default_timeout=60).run()
    at.button[0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Irrigação" in m.value for m in at.subheader)


def test_quiz_corrige():
    from tutor_fuzzy.quiz.questoes import GERADORES, montar_quiz
    # pelo app.py, porque a página usa st.page_link para as outras páginas
    at = AppTest.from_file(PAGINAS[0], default_timeout=60)
    at.switch_page("paginas/quiz.py").run()
    assert not at.exception, [e.value for e in at.exception]
    questoes = montar_quiz(list(GERADORES), 6, 2026, True)
    # responde certo nas numéricas e na primeira opção nas de escolha
    numericas = [q for q in questoes if q.tipo == "numero"]
    for caixa, q in zip(at.text_input, numericas):
        caixa.set_value(f"{q.resposta:.2f}".replace(".", ","))
    escolhas = [q for q in questoes if q.tipo == "escolha"]
    radios = [r for r in at.radio if str(r.key).startswith("r_")]
    assert len(radios) == len(escolhas)
    for r, q in zip(radios, escolhas):
        r.set_value(q.opcoes[0])
    next(b for b in at.button if b.label == "Corrigir").click().run()
    assert not at.exception, [e.value for e in at.exception]
    acertos_esperados = len(numericas) + sum(q.resposta == 0 for q in questoes if q.tipo == "escolha")
    assert any(m.value.startswith(f"{acertos_esperados} de 6 certas") for m in at.subheader)
    assert any("Metrô de Sendai" in m.value for m in at.subheader)  # aba de aplicações


def test_campo_modelo_e_uma_lista(monkeypatch):
    from tutor_fuzzy.llm import provedores
    monkeypatch.setattr(provedores.ProvedorGemini, "modelos_disponiveis",
                        lambda self, client=None: ["gemini-3.8-flash", "gemini-9-pro"])
    at = AppTest.from_file(PAGINAS[4], default_timeout=60)
    at.session_state["ia_provedor"] = "gemini"
    at.run()
    at.text_input(key="ia_chave_gemini").set_value("chave-de-teste").run()
    sel = at.selectbox(key="ia_modelo_sel_gemini")
    assert sel.value == "gemini-3.8-flash"
    assert "gemini-9-pro" in sel.options and "Outro (digitar o nome)" in sel.options
    sel.set_value("Outro (digitar o nome)").run()
    assert not at.exception
    assert at.text_input(key="ia_modelo_outro_gemini") is not None
