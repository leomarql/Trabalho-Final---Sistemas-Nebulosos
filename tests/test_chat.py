"""Conversa em segundo plano: a resposta continua sendo gerada fora da execução da página."""
import time

import pytest

from streamlit.testing.v1 import AppTest


def _script_lento():
    import time as _t

    import streamlit as st

    from tutor_fuzzy.llm.provedores import ErroProvedor, Provedor
    from tutor_fuzzy.ui import chat

    class Lento(Provedor):
        nome, modelo = "Lento", "lento"

        def responder(self, sistema, mensagens, max_tokens=2000):
            if "falhe" in mensagens[-1]["content"]:
                raise ErroProvedor("servidor fora do ar")
            for i in range(3):
                _t.sleep(0.05)
                yield f"parte {i} "

    if "ini" not in st.session_state:
        st.session_state.ini = True
        chat.iniciar(st.session_state.get("pergunta", "o que é uma t-norma?"), Lento(), "iniciante")
    chat.concluir_se_pronta()
    st.session_state.n = len(chat.historico())


def _ate_responder(at, n=2):
    for _ in range(100):
        at.run()
        if at.session_state["n"] >= n:
            return at
        time.sleep(0.05)
    raise AssertionError("a resposta não terminou")


def test_resposta_gerada_em_segundo_plano():
    at = AppTest.from_function(_script_lento, default_timeout=30)
    at.run()
    assert at.session_state["n"] == 1  # a pergunta já está no histórico; a resposta, ainda não
    _ate_responder(at)
    resposta = at.session_state["chat"][1]
    assert resposta["role"] == "assistant" and resposta["content"] == "parte 0 parte 1 parte 2 "
    assert resposta["faltando"] == [] and resposta["aviso"] is None


def test_falha_do_provedor_cai_no_offline_com_aviso():
    at = AppTest.from_function(_script_lento, default_timeout=30)
    at.session_state["pergunta"] = "o que é uma t-norma? falhe"
    _ate_responder(at)
    resposta = at.session_state["chat"][1]
    assert "servidor fora do ar" in resposta["aviso"] and "modo offline" in resposta["aviso"]
    assert "t-norma" in resposta["content"]


def test_chat_flutuante_nas_outras_paginas():
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    # começa minimizado: só o botão redondo
    assert not [c for c in at.chat_input if c.key == "flutuante_entrada"]
    at.button(key="chat_abrir").click().run()
    assert at.chat_input(key="flutuante_entrada") is not None
    at.chat_input(key="flutuante_entrada").set_value("O que é uma s-norma?").run()
    assert not at.exception, [e.value for e in at.exception]
    hist = at.session_state["chat"]
    assert hist[0]["content"] == "O que é uma s-norma?" and "s-norma" in hist[1]["content"]
    # a mesma conversa aparece na página do Tutor, onde o chat flutuante não é desenhado
    at.switch_page("paginas/tutor.py").run()
    assert not at.exception
    assert any("s-norma" in m.value for m in at.markdown)

    # continua aberto em outra página e numa nova execução; só fecha pelo botão de minimizar
    at.switch_page("paginas/conjuntos.py").run()
    assert not at.exception
    assert at.chat_input(key="flutuante_entrada") is not None
    at.button(key="chat_minimizar").click().run()
    assert not [c for c in at.chat_input if c.key == "flutuante_entrada"]
    assert at.button(key="chat_abrir").label == "💬 Tutor"


def test_resposta_da_ia_entra_no_registro_de_validacao():
    at = AppTest.from_function(_script_lento, default_timeout=30)
    _ate_responder(at)
    reg = at.session_state["registro_ia"]
    assert len(reg) == 1 and reg[0]["origem"] == "Tutor (chat)" and reg[0]["modelo"] == "lento"
    assert reg[0]["pedido"] == "o que é uma t-norma?" and reg[0]["veredito"] == "Não conferida"


def test_resposta_offline_nao_entra_no_registro():
    at = AppTest.from_function(_script_lento, default_timeout=30)
    at.session_state["pergunta"] = "o que é uma t-norma? falhe"
    _ate_responder(at)
    assert not at.session_state["registro_ia"] if "registro_ia" in at.session_state else True



@pytest.mark.parametrize("pagina", ["Inferência passo a passo", "Simulador de controle", "Início"])
def test_offline_no_chat_flutuante_responde_a_pergunta_e_nao_a_pagina(pagina):
    """A nota "O aluno está na página X do app" não pode puxar o verbete sobre o próprio app."""
    from tutor_fuzzy.llm import prompts
    from tutor_fuzzy.llm.conhecimento import buscar
    from tutor_fuzzy.llm.provedores import ProvedorOffline
    pergunta = "Por que a saída é calculada pelo centroide?"
    conteudo = (f"(O aluno está na página {pagina} do app.)\n\n"
                + prompts.pergunta_com_contexto(pergunta, buscar(pergunta), None))
    texto = "".join(ProvedorOffline().responder("", [{"role": "user", "content": conteudo}]))
    assert texto.startswith("**Defuzzificação**"), texto[:80]
