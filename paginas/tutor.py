import streamlit as st

from tutor_fuzzy.llm.provedores import ProvedorOffline
from tutor_fuzzy.ui import chat
from tutor_fuzzy.ui.ia import ia_da_pagina

st.title("Tutor")
provedor, nivel = ia_da_pagina()
offline = isinstance(provedor, ProvedorOffline)
st.caption(f"Respondendo com: **{provedor.nome}**"
           + (" (respostas da base de conhecimento conferida)" if offline else "")
           + ". A resposta continua sendo escrita se você trocar de página, e o chat do canto "
             "da tela mostra a mesma conversa.")

rastro = st.session_state.get("ultimo_rastro")
usar_rastro = False
if rastro:
    usar_rastro = st.toggle(
        f"Incluir o último cálculo da página de inferência ({rastro.get('sistema')}, "
        f"{rastro.get('tipo')}) como contexto", value=True, disabled=offline,
        help="O tutor poderá explicar esse resultado específico, citando só os números calculados.")

chat.painel(provedor, nivel, ctx=rastro if usar_rastro else None, pagina="Tutor")
