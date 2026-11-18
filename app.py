"""Tutor Fuzzy. Execute com:  streamlit run app.py"""
import streamlit as st

from tutor_fuzzy.ui import chat
from tutor_fuzzy.ui.ia import CHAVE_IA_DA_EXECUCAO, config_ia

st.set_page_config(page_title="Tutor Fuzzy", page_icon="🌫️", layout="wide")

PAGINAS = {
    "inicio": st.Page("paginas/inicio.py", title="Início", icon="🏠", default=True),
    "conjuntos": st.Page("paginas/conjuntos.py", title="Conjuntos nebulosos", icon="📈"),
    "inferencia": st.Page("paginas/inferencia.py", title="Inferência passo a passo", icon="🧮"),
    "controle": st.Page("paginas/controle.py", title="Simulador de controle", icon="🎛️"),
    "gerador": st.Page("paginas/gerador.py", title="Gerador de exemplos", icon="✨"),
    "quiz": st.Page("paginas/quiz.py", title="Quiz e aplicações", icon="📝"),
    "jogo": st.Page("paginas/jogo.py", title="Desafio do controlador", icon="🎮"),
    "tutor": st.Page("paginas/tutor.py", title="Tutor (chat)", icon="💬"),
    "validacao": st.Page("paginas/validacao.py", title="Validação da IA", icon="🔎"),
}

pagina = st.navigation(list(PAGINAS.values()))

# A configuração da IA fica na barra lateral de todas as páginas. Assim a chave não se perde ao
# trocar de página e o chat flutuante tem um provedor em qualquer lugar do app.
provedor, nivel = config_ia()
st.session_state[CHAVE_IA_DA_EXECUCAO] = (provedor, nivel)

# Chat flutuante no canto inferior direito (menos na própria página do Tutor). Ele só fecha
# pelo botão de minimizar, então dá para ler a conversa enquanto se mexe na página.
if pagina.title != PAGINAS["tutor"].title:
    chat.flutuante(provedor, nivel, pagina.title)

try:
    pagina.run()
finally:
    st.session_state.pop(CHAVE_IA_DA_EXECUCAO, None)
