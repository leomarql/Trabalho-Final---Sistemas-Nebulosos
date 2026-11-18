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
    "tutor": st.Page("paginas/tutor.py", title="Tutor (chat)", icon="💬"),
}

pagina = st.navigation(list(PAGINAS.values()))

# A configuração da IA fica na barra lateral de todas as páginas. Assim a chave não se perde ao
# trocar de página e o chat flutuante tem um provedor em qualquer lugar do app.
provedor, nivel = config_ia()
st.session_state[CHAVE_IA_DA_EXECUCAO] = (provedor, nivel)

# Chat flutuante no canto inferior direito (menos na própria página do Tutor).
if pagina.title != PAGINAS["tutor"].title:
    st.html("""<style>
    .st-key-chat_flutuante {position: fixed; right: 1.5rem; bottom: 1.25rem; z-index: 999990;
                            width: auto !important;}
    .st-key-chat_flutuante button {box-shadow: 0 4px 14px rgba(0,0,0,.18); border-radius: 999px;}
    div[data-testid="stPopoverBody"]:has(.st-key-chat_flutuante_corpo) {width: min(440px, 92vw);}
    </style>""")
    rodando = chat.tarefa_atual() is not None
    with st.container(key="chat_flutuante"):
        with st.popover("💬 Tutor" + (" (respondendo...)" if rodando else ""), type="primary"):
            with st.container(key="chat_flutuante_corpo"):
                st.caption(f"Respondendo com: {provedor.nome}. A conversa é a mesma da página Tutor.")
                chat.painel(provedor, nivel, pagina=pagina.title, compacto=True, prefixo="flutuante")

try:
    pagina.run()
finally:
    st.session_state.pop(CHAVE_IA_DA_EXECUCAO, None)
