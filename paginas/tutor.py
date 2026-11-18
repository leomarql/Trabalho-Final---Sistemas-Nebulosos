import streamlit as st

from tutor_fuzzy.llm import prompts
from tutor_fuzzy.llm.conhecimento import buscar
from tutor_fuzzy.llm.provedores import ErroProvedor, ProvedorOffline
from tutor_fuzzy.ui.ia import avisos_na_tela, config_ia, mostrar_verificacao

st.title("Tutor")
provedor, nivel = config_ia()
offline = isinstance(provedor, ProvedorOffline)
st.caption(f"Respondendo com: **{provedor.nome}**"
           + (" (respostas da base de conhecimento conferida)" if offline else ""))

rastro = st.session_state.get("ultimo_rastro")
usar_rastro = False
if rastro:
    usar_rastro = st.toggle(
        f"Incluir o último cálculo da página de inferência ({rastro.get('sistema')}, "
        f"{rastro.get('tipo')}) como contexto", value=True, disabled=offline,
        help="O tutor poderá explicar esse resultado específico, citando só os números calculados.")

if "chat" not in st.session_state:
    st.session_state.chat = []

SUGESTOES = ["O que é um α-corte?", "Qual a diferença entre Mamdani e Sugeno?",
             "Por que o centroide é o método mais usado em controle?",
             "Grau de pertinência é a mesma coisa que probabilidade?"]
if not st.session_state.chat:
    st.markdown("Pergunte qualquer coisa sobre conjuntos nebulosos, inferência ou controle. Algumas ideias:")
    cols = st.columns(len(SUGESTOES))
    for c, s in zip(cols, SUGESTOES):
        if c.button(s, width="stretch"):
            st.session_state.pergunta_sugerida = s
            st.rerun()

for m in st.session_state.chat:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

pergunta = st.chat_input("Escreva sua pergunta") or st.session_state.pop("pergunta_sugerida", None)
if pergunta:
    st.session_state.chat.append({"role": "user", "content": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)
    verbetes = buscar(pergunta)
    ctx = rastro if (usar_rastro and not offline) else None
    # o histórico vai sem os blocos de contexto; só a última pergunta leva material e cálculo
    historico = st.session_state.chat[:-1][-10:]
    mensagens = historico + [{"role": "user",
                              "content": prompts.pergunta_com_contexto(pergunta, verbetes, ctx)}]
    with st.chat_message("assistant"):
        avisos_na_tela(provedor)
        try:
            resposta = st.write_stream(provedor.responder(prompts.sistema(nivel), mensagens))
        except ErroProvedor as e:
            st.warning(f"Não foi possível usar o modelo de linguagem: {e}. Por enquanto, a resposta "
                       "vem do modo offline.", icon="⚠️")
            resposta = st.write_stream(ProvedorOffline().responder("", mensagens[-1:]))
        usado = getattr(provedor, "modelo_usado", None)
        if usado and usado != getattr(provedor, "modelo", usado):
            st.caption(f"O modelo {provedor.modelo} não respondeu agora (indisponível ou sobrecarregado); "
                       f"quem respondeu foi o {usado}.")
        if not offline:
            mostrar_verificacao(resposta, ctx or {}, [v.texto for v in verbetes])
        if verbetes and not offline:
            st.caption("Material de apoio usado: " + "; ".join(v.titulo for v in verbetes))
    st.session_state.chat.append({"role": "assistant", "content": resposta})

if st.session_state.chat and st.button("Limpar conversa"):
    st.session_state.chat = []
    st.rerun()
