"""Página Validação da IA e explicação do simulador pelo modelo de linguagem."""
from streamlit.testing.v1 import AppTest


def _pagina_com_registro():
    import streamlit as st

    from tutor_fuzzy.ui import registro

    if "pronto" not in st.session_state:
        st.session_state.pronto = True
        registro.anotar("Tutor (chat)", "o que é uma t-norma?", "Uma t-norma generaliza o E.", "modelo-x")
        registro.anotar("Quiz", "comentar erro", "O valor certo é 0,97.", "modelo-x", ["0,97"])
    exec(open("paginas/validacao.py", encoding="utf-8").read(), {"__name__": "__main__"})


def test_validacao_sem_registros():
    at = AppTest.from_file("../paginas/validacao.py", default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("checkpoints conferem" in s.value and s.value.startswith("8 de 8") for s in at.success)
    assert at.info  # aviso de que ainda não há respostas


def test_validacao_anota_veredito_e_exporta_csv():
    at = AppTest.from_function(_pagina_com_registro, default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("0,97" in w.value for w in at.warning)  # número sem respaldo destacado
    at.radio(key="val_veredito_1").set_value("Correta").run()
    at.text_input(key="val_fonte_1").set_value("Jang, seção 2.5").run()
    reg = at.session_state["registro_ia"]
    assert reg[0]["veredito"] == "Correta" and reg[0]["fonte"] == "Jang, seção 2.5"
    from tutor_fuzzy.ui import registro
    assert registro.COLUNAS[0] == "id"


def _simulador_com_ia():
    import streamlit as st

    from tutor_fuzzy.llm.provedores import Provedor
    from tutor_fuzzy.ui.ia import CHAVE_IA_DA_EXECUCAO

    class Falso(Provedor):
        nome, modelo = "Falso", "falso-1"

        def responder(self, sistema, mensagens, max_tokens=2000):
            st.session_state.pedido = mensagens[-1]["content"]
            yield "O erro de 0,922 ativou a regra P."

    st.session_state[CHAVE_IA_DA_EXECUCAO] = (Falso(), "iniciante")
    exec(open("paginas/controle.py", encoding="utf-8").read(), {"__name__": "__main__"})


def test_simulador_explica_o_instante_com_a_ia():
    at = AppTest.from_function(_simulador_com_ia, default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    botao = next(b for b in at.button if b.label.startswith("Explicar este instante"))
    botao.click().run()
    assert not at.exception, [e.value for e in at.exception]
    pedido = at.session_state["pedido"]
    assert "<calculo>" in pedido and "indices_de_desempenho" in pedido and "IAE" in pedido
    reg = at.session_state["registro_ia"]
    assert reg[-1]["origem"] == "Simulador de controle" and reg[-1]["modelo"] == "falso-1"


def _conjuntos_com_ia():
    import streamlit as st

    from tutor_fuzzy.llm.provedores import Provedor
    from tutor_fuzzy.ui.ia import CHAVE_IA_DA_EXECUCAO

    class Falso(Provedor):
        nome, modelo = "Falso", "falso-1"

        def responder(self, sistema, mensagens, max_tokens=2000):
            st.session_state.pedido = mensagens[-1]["content"]
            yield "Em x = 4 o grau é 0,667, e o α-corte em 0,5 vai de 3,5 a 6,5."

    st.session_state[CHAVE_IA_DA_EXECUCAO] = (Falso(), "iniciante")
    exec(open("paginas/conjuntos.py", encoding="utf-8").read(), {"__name__": "__main__"})


def test_conjuntos_explica_a_funcao_com_a_ia():
    at = AppTest.from_function(_conjuntos_com_ia, default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    botao = next(b for b in at.button if b.label.startswith("Explicar esta função"))
    botao.click().run()
    assert not at.exception, [e.value for e in at.exception]
    pedido = at.session_state["pedido"]
    assert "<calculo>" in pedido and "grau_em_x" in pedido and "alfa_corte" in pedido
    assert not at.warning  # todos os números citados vêm do cálculo
    reg = at.session_state["registro_ia"]
    assert reg[-1]["origem"] == "Conjuntos nebulosos" and reg[-1]["modelo"] == "falso-1"
