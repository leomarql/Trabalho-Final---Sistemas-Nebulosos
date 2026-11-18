import random

import streamlit as st

from tutor_fuzzy.llm import prompts
from tutor_fuzzy.llm.provedores import ErroProvedor, ProvedorOffline
from tutor_fuzzy.quiz.aplicacoes import APLICACOES
from tutor_fuzzy.quiz.questoes import GERADORES, ler_numero, montar_quiz, nota
from tutor_fuzzy.ui import registro
from tutor_fuzzy.ui.ia import avisos_na_tela, ia_da_pagina, modelo_de, mostrar_verificacao

st.title("Quiz e aplicações reais")
provedor, nivel = ia_da_pagina()

aba_quiz, aba_apl = st.tabs(["Quiz", "Aplicações reais"])

# --------------------------------------------------------------------------- quiz
with aba_quiz:
    st.markdown("As questões numéricas são sorteadas com valores novos a cada rodada, e a resposta "
                "certa é calculada pelo mesmo código testado do resto do app. Aceita vírgula ou "
                "ponto, com duas casas decimais.")
    temas_todos = list(GERADORES)
    c1, c2, c3 = st.columns([5, 1, 1])
    temas = c1.multiselect("Temas", temas_todos, default=temas_todos)
    n = c2.number_input("Questões", 3, 12, 6)
    conceituais = c3.toggle("Conceituais", True, help="Inclui questões de múltipla escolha sobre a teoria.")

    if "quiz_semente" not in st.session_state:
        st.session_state.quiz_semente = 2026
    if st.button("Novo quiz", type="primary"):
        st.session_state.quiz_semente = random.randrange(10 ** 6)
        st.session_state.pop("quiz_corrigido", None)
    semente = st.session_state.quiz_semente
    questoes = montar_quiz(temas, int(n), semente, conceituais)
    chave = f"{semente}-{'|'.join(temas)}-{n}-{conceituais}"

    if not questoes:
        st.info("Escolha pelo menos um tema.")
    else:
        with st.form(f"quiz_{chave}"):
            for i, q in enumerate(questoes, 1):
                with st.container(border=True):
                    st.caption(f"Questão {i} · {q.tema}")
                    st.markdown(q.enunciado)
                    if q.tipo == "escolha":
                        st.radio("Resposta", q.opcoes, index=None, key=f"r_{chave}_{i}",
                                 label_visibility="collapsed")
                    else:
                        st.text_input("Resposta", key=f"r_{chave}_{i}", placeholder="ex.: 0,45",
                                      label_visibility="collapsed")
            if st.form_submit_button("Corrigir", type="primary"):
                st.session_state.quiz_corrigido = chave

        if st.session_state.get("quiz_corrigido") == chave:
            def entrada_de(i, q):
                v = st.session_state.get(f"r_{chave}_{i}")
                if q.tipo == "escolha":
                    return None if v is None else q.opcoes.index(v)
                return v

            resultados = [q.corrigir(entrada_de(i, q)) for i, q in enumerate(questoes, 1)]
            acertos = sum(r is True for r in resultados)
            placar = st.session_state.setdefault("quiz_placar", {})
            placar[chave] = (acertos, len(questoes))
            st.subheader(f"{acertos} de {len(questoes)} certas. {nota(acertos, len(questoes))}")
            tot_a = sum(a for a, _ in placar.values())
            tot_n = sum(t for _, t in placar.values())
            if len(placar) > 1:
                st.caption(f"Nesta sessão: {tot_a} de {tot_n} em {len(placar)} quizzes.")

            online = not isinstance(provedor, ProvedorOffline)
            for i, (q, r) in enumerate(zip(questoes, resultados), 1):
                entrada = entrada_de(i, q)
                icone = "✅" if r else ("⬜" if r is None else "❌")
                with st.expander(f"{icone} Questão {i}: resposta certa {q.resposta_texto()}", expanded=not r):
                    if r is None:
                        if q.tipo == "numero" and entrada and ler_numero(entrada) is None:
                            st.caption(f"Não entendi \"{entrada}\" como número.")
                        else:
                            st.caption("Sem resposta.")
                    elif not r:
                        sua = q.opcoes[int(entrada)] if q.tipo == "escolha" else entrada
                        st.markdown(f"Sua resposta: {sua}")
                    st.markdown(q.explicacao)
                    st.caption(f"Fonte: {q.fonte}")
                    if r is False and online:
                        if st.button("Comentar meu erro com a IA", key=f"ia_{chave}_{i}"):
                            sua = q.opcoes[int(entrada)] if q.tipo == "escolha" else str(entrada)
                            avisos_na_tela(provedor)
                            try:
                                texto = st.write_stream(provedor.responder(
                                    prompts.sistema(nivel),
                                    [{"role": "user", "content": prompts.pedido_correcao(
                                        q.enunciado, sua, q.dados, q.explicacao)}]))
                                faltando = mostrar_verificacao(
                                    texto, q.dados, {"resposta": q.resposta, "aluno": ler_numero(sua) or 0},
                                    q.enunciado + " " + q.explicacao)
                                registro.anotar("Quiz", f"Comentar o erro na questão: {q.enunciado} "
                                                f"(resposta do aluno: {sua})", texto, modelo_de(provedor),
                                                faltando)
                            except ErroProvedor as e:
                                st.error(f"Não foi possível usar o modelo de linguagem: {e}")

# --------------------------------------------------------------------------- aplicações
with aba_apl:
    st.markdown("Onde a lógica nebulosa saiu do papel. Cada caso aponta o conceito da disciplina "
                "por trás dele e um experimento para fazer no app.")
    for a in APLICACOES:
        with st.container(border=True):
            st.subheader(a.titulo)
            st.caption(a.quando)
            st.markdown(a.resumo)
            st.markdown(f"**Conceitos da disciplina:** {a.conceitos}")
            st.markdown(f"**Experimente:** {a.experimento}")
            st.page_link(a.pagina, label=f"Abrir {a.rotulo_pagina}", icon="➡️")
            st.caption(f"Referência: {a.referencia} [Conferir a fonte]({a.link})")
