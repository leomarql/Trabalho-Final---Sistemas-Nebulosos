"""Página inicial."""
import streamlit as st

st.title("Tutor Fuzzy")
st.markdown(
    "#### Sistemas nebulosos explicados com IA generativa\n"
    "Recurso educacional do trabalho final de **Sistemas Nebulosos (UFMG)**.")

st.markdown("""
**Como funciona.** O programa faz todas as contas (pertinência, operadores, inferência e
defuzzificação) e mostra cada passo. As explicações em texto só usam os números que o
programa calculou, e um verificador automático confere se nenhum número foi inventado.
Isso vale tanto para o modo offline quanto para o modo com modelo de linguagem.
""")

c1, c2 = st.columns(2)
with c1:
    st.subheader("Módulos")
    st.page_link("paginas/conjuntos.py", label="Conjuntos nebulosos", icon="📈")
    st.caption("Funções de pertinência, clássico x nebuloso, α-cortes, t-normas, s-normas, "
               "complementos e modificadores.")
    st.page_link("paginas/inferencia.py", label="Inferência passo a passo", icon="🧮")
    st.caption("Mamdani e Sugeno: fuzzificação, disparo das regras, implicação, agregação e "
               "defuzzificação, com explicação de cada passo.")
    st.page_link("paginas/controle.py", label="Simulador de controle", icon="🎛️")
    st.caption("Tanque de nível e processo do EC3: nebuloso x PI x liga-desliga, com as regras "
               "ativas em cada instante.")
    st.page_link("paginas/gerador.py", label="Gerador de exemplos", icon="✨")
    st.caption("A IA propõe um sistema nebuloso para um tema; o programa valida e executa.")
    st.page_link("paginas/quiz.py", label="Quiz e aplicações reais", icon="📝")
    st.caption("Questões com valores sorteados e correção explicada passo a passo, e onde a lógica "
               "nebulosa já foi usada de verdade.")
    st.page_link("paginas/tutor.py", label="Tutor (chat)", icon="💬")
    st.caption("Tire dúvidas. Funciona offline ou com Claude, Gemini ou OpenAI.")
    st.page_link("paginas/validacao.py", label="Validação da IA", icon="🔎")
    st.caption("Checkpoints de precisão e conferência das respostas da IA com o livro e os slides.")
with c2:
    st.subheader("Jogue")
    st.page_link("paginas/jogo.py", label="Desafio do controlador", icon="🎮")
    st.caption("Vila Nebulosa precisa de água: transforme o caderno de um operador em regras "
               "nebulosas, vença o controlador PI e segure um vazamento. Quatro fases, até três "
               "estrelas em cada.")

st.divider()
st.caption("Os resultados numéricos são conferidos por testes automáticos contra exemplos "
           "resolvidos à mão, o exercício dos slides da disciplina e o scikit-fuzzy. "
           "Veja `docs/checkpoints.md` no repositório.")
