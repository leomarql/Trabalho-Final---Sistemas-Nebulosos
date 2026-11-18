"""Tutor Fuzzy. Execute com:  streamlit run app.py"""
import streamlit as st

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

st.navigation(list(PAGINAS.values())).run()
