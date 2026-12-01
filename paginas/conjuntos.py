import numpy as np
import plotly.graph_objects as go
import streamlit as st

from tutor_fuzzy.explicacao import explicar_pertinencia
from tutor_fuzzy.explicacao.formato import num
from tutor_fuzzy.llm import prompts
from tutor_fuzzy.llm.provedores import ProvedorOffline
from tutor_fuzzy.nucleo import operadores as op
from tutor_fuzzy.nucleo.pertinencia import TIPOS, FuncaoPertinencia
from tutor_fuzzy.ui import graficos as gr
from tutor_fuzzy.ui.ia import explicar_rastro, ia_da_pagina

st.title("Conjuntos nebulosos")
provedor, nivel_ia = ia_da_pagina()

X = np.linspace(0, 10, 1001)
PASSO = X[1] - X[0]


def editor_mf(chave: str, padrao_tipo="trimf", padrao=None, rotulo="Tipo"):
    """Widgets para escolher uma função de pertinência em [0, 10]."""
    nomes = {k: v.nome for k, v in TIPOS.items() if k != "singleton"}
    tipo = st.selectbox(rotulo, list(nomes), format_func=nomes.get,
                        index=list(nomes).index(padrao_tipo), key=f"{chave}_tipo")
    padroes = {"trimf": [2.0, 5.0, 8.0], "trapmf": [1.0, 3.0, 6.0, 8.0], "gaussmf": [1.5, 5.0],
               "gbellmf": [2.0, 3.0, 5.0], "sigmf": [2.0, 5.0]}
    vals = (padrao if padrao and len(padrao) == len(TIPOS[tipo].parametros) else padroes[tipo])
    params = []
    cols = st.columns(len(TIPOS[tipo].parametros))
    limites = {"sigma": (0.1, 5.0), "b": (0.5, 10.0)}
    for c, nome, v in zip(cols, TIPOS[tipo].parametros, vals):
        lo, hi = limites.get(nome, (-10.0, 10.0) if (tipo == "sigmf" and nome == "a") else (0.0, 10.0))
        if tipo == "gbellmf" and nome == "a":
            lo, hi = 0.2, 5.0
        params.append(c.slider(nome, lo, hi, float(v), 0.1, key=f"{chave}_{tipo}_{nome}"))
    if tipo in ("trimf", "trapmf") and params != sorted(params):
        st.caption("Os parâmetros foram ordenados, porque a função exige a ≤ b ≤ c"
                   + (" ≤ d." if tipo == "trapmf" else "."))
        params = sorted(params)
    return FuncaoPertinencia(tipo, params)


aba1, aba2, aba3, aba4 = st.tabs(["Funções de pertinência", "Clássico x nebuloso",
                                  "Operadores", "Modificadores"])

# --------------------------------------------------------------------------- 1
with aba1:
    col_c, col_g = st.columns([1, 2])
    with col_c:
        mf = editor_mf("mf1")
        x0 = st.slider("Ponto x", 0.0, 10.0, 4.0, 0.05, key="x0")
        alfa = st.slider("α do α-corte", 0.0, 1.0, 0.5, 0.05)
    mu = mf(X)
    g = mf.grau(x0)
    with col_g:
        fig = go.Figure()
        corte = op.alfa_corte(X, mu, alfa) if alfa > 0 else op.suporte(X, mu)
        for ini, fim in op.intervalos(corte, PASSO):
            fig.add_vrect(x0=ini, x1=fim, fillcolor=gr.rgba(gr.CORES[2], 0.15), line_width=0)
        fig.add_hline(y=alfa, line=dict(color=gr.CORES[2], width=1, dash="dash"),
                      annotation_text=f"α = {num(alfa)}", annotation_position="top left")
        gr.curva(fig, X, mu, "μ_A(x)", 0, preencher=True)
        fig.add_trace(go.Scatter(x=[x0], y=[g], mode="markers", name=f"μ_A({x0:g})",
                                 marker=dict(size=10, color=gr.DESTAQUE)))
        gr.linha_vertical(fig, x0)
        st.plotly_chart(gr.layout(fig, f"{TIPOS[mf.tipo].nome}: μ_A({num(x0)}) = {num(g, 3)}", "x"),
                        width="stretch")
    st.latex(TIPOS[mf.tipo].formula)
    st.info(explicar_pertinencia(mf.tipo, mf.params, x0, g))

    def fmt_int(pontos, aberto=False):
        """Intervalos amostrados. O suporte é aberto: os extremos com μ = 0 ficam de fora."""
        iv = op.intervalos(pontos, PASSO)
        partes = []
        for a, b in iv:
            if aberto:
                esq = "(" if a > X[0] else "["
                dir_ = ")" if b < X[-1] else "]"
                a = a - PASSO if a > X[0] else a
                b = b + PASSO if b < X[-1] else b
                partes.append(f"{esq}{num(a)}; {num(b)}{dir_}")
            else:
                partes.append(f"[{num(a)}; {num(b)}]")
        return " ∪ ".join(partes) or "∅"

    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Altura", num(op.altura(mu), 3))
    p2.metric("Normal?", "sim" if op.eh_normal(mu) else "não")
    p3.metric("Convexo?", "sim" if op.eh_convexo(mu) else "não")
    p4.metric(f"α-corte (α = {num(alfa)})", fmt_int(op.alfa_corte(X, mu, alfa)))
    st.markdown(f"**Suporte** (μ > 0) em [0, 10]: {fmt_int(op.suporte(X, mu), aberto=True)}  \n"
                f"**Núcleo** (μ = 1): {fmt_int(op.nucleo(X, mu))}")
    if mf.tipo in ("gaussmf", "gbellmf", "sigmf"):
        st.caption("Gaussiana, sino e sigmoide nunca chegam exatamente a zero; o suporte "
                   "mostrado é o que aparece dentro do universo amostrado.")

    # ----------------------------------------------------------------------- explicação por IA
    st.subheader("Explicação da IA")
    if isinstance(provedor, ProvedorOffline):
        st.caption("A explicação acima é montada pelo próprio programa. Para uma explicação escrita "
                   "por um modelo de linguagem, escolha um provedor na barra lateral.")
    else:
        dados_mf = {
            "funcao": TIPOS[mf.tipo].nome, "tipo": mf.tipo,
            "parametros": dict(zip(TIPOS[mf.tipo].parametros, [round(v, 4) for v in mf.params])),
            "universo": [0, 10], "x": round(x0, 4), "grau_em_x": round(g, 4), "alfa": round(alfa, 4),
            "alfa_corte": fmt_int(op.alfa_corte(X, mu, alfa)),
            "altura": round(op.altura(mu), 4), "normal": op.eh_normal(mu),
            "convexo": op.eh_convexo(mu), "suporte": fmt_int(op.suporte(X, mu), aberto=True),
            "nucleo": fmt_int(op.nucleo(X, mu)),
            "explicacao_do_programa": explicar_pertinencia(mf.tipo, mf.params, x0, g),
        }
        chave_mf = repr(sorted(dados_mf.items())) + provedor.nome + nivel_ia
        if st.button(f"Explicar esta função com {provedor.nome}"):
            with st.container(border=True):
                texto = explicar_rastro(
                    provedor, dados_mf, nivel_ia, pedido=prompts.pedido_explicacao_pertinencia(dados_mf),
                    origem="Conjuntos nebulosos",
                    descricao=f"Explicar a função {TIPOS[mf.tipo].nome.lower()} em x = {num(x0)}")
            if texto:
                st.session_state["exp_ia_mf"] = (chave_mf, texto)
        elif st.session_state.get("exp_ia_mf", (None,))[0] == chave_mf:
            with st.container(border=True):
                st.markdown(st.session_state["exp_ia_mf"][1])

# --------------------------------------------------------------------------- 2
with aba2:
    st.markdown("**A água está morna?** No conjunto clássico, 29,9 °C e 30 °C recebem respostas "
                "opostas. No conjunto nebuloso, a mudança é gradual.")
    T = np.linspace(0, 60, 1201)
    c1, c2 = st.columns([1, 2])
    with c1:
        lim = st.slider("Morna no conjunto clássico (°C)", 0, 60, (30, 40))
        trap = st.slider("Trapézio nebuloso [a, b, c, d] (°C): a e d", 0, 60, (25, 45))
        nucleo_ = st.slider("b e c (núcleo)", 0, 60, (30, 40))
        t0 = st.slider("Temperatura da água (°C)", 0.0, 60.0, 29.5, 0.5)
    params = sorted([trap[0], nucleo_[0], nucleo_[1], trap[1]])
    morna = FuncaoPertinencia("trapmf", params)
    classico = ((T >= lim[0]) & (T <= lim[1])).astype(float)
    with c2:
        fig = go.Figure()
        gr.curva(fig, T, classico, "clássico (0 ou 1)", 1, tracejado=True)
        gr.curva(fig, T, morna(T), "nebuloso", 0, preencher=True)
        gr.linha_vertical(fig, t0, f"{num(t0, 1)} °C")
        st.plotly_chart(gr.layout(fig, "Conjunto 'água morna'", "temperatura (°C)"),
                        width="stretch")
    gc = 1.0 if lim[0] <= t0 <= lim[1] else 0.0
    gn = morna.grau(t0)
    m1, m2 = st.columns(2)
    m1.metric("Pertinência clássica", num(gc))
    m2.metric("Pertinência nebulosa", num(gn, 3))
    st.info(f"A {num(t0, 1)} °C, a água {'é' if gc else 'não é'} morna para a lógica clássica. "
            f"Para a lógica nebulosa ela é morna com grau {num(gn, 3)}: "
            + ("totalmente morna." if gn >= 1 else "nada morna." if gn == 0 else
               "parcialmente morna, o que representa melhor a imprecisão da palavra 'morna'."))

# --------------------------------------------------------------------------- 3
with aba3:
    ca, cb = st.columns(2)
    with ca:
        st.markdown("**Conjunto A**")
        A = editor_mf("opA", "trimf", [1.0, 4.0, 7.0], "Tipo de A")(X)
    with cb:
        st.markdown("**Conjunto B**")
        B = editor_mf("opB", "trimf", [3.0, 6.0, 9.0], "Tipo de B")(X)
    c1, c2, c3 = st.columns(3)
    tn = c1.selectbox("Interseção (t-norma)", list(op.T_NORMAS), format_func=lambda k: op.T_NORMAS[k][0])
    sn = c2.selectbox("União (s-norma)", list(op.S_NORMAS), format_func=lambda k: op.S_NORMAS[k][0])
    comp = c3.selectbox("Complemento de A", ["zadeh", "sugeno", "yager"],
                        format_func=lambda k: {"zadeh": "Zadeh", "sugeno": "Sugeno", "yager": "Yager"}[k])
    if comp == "sugeno":
        lam = c3.slider("λ", -0.9, 10.0, 2.0, 0.1)
        NA = op.complemento_sugeno(A, lam)
    elif comp == "yager":
        w = c3.slider("w", 0.1, 5.0, 2.0, 0.1)
        NA = op.complemento_yager(A, w)
    else:
        NA = op.complemento_zadeh(A)
    inter = op.t_norma(tn)(A, B)
    uniao = op.s_norma(sn)(A, B)
    g1, g2, g3 = st.columns(3)
    for col, res, titulo, formula in [(g1, inter, f"A ∩ B ({op.T_NORMAS[tn][0].lower()})", op.FORMULAS[tn]),
                                      (g2, uniao, f"A ∪ B ({op.S_NORMAS[sn][0].lower()})", op.FORMULAS[sn]),
                                      (g3, NA, "complemento de A", op.FORMULAS[comp])]:
        with col:
            fig = go.Figure()
            gr.curva(fig, X, A, "A", 0, tracejado=True, largura=1.5)
            if res is not NA:
                gr.curva(fig, X, B, "B", 1, tracejado=True, largura=1.5)
            gr.curva(fig, X, res, "resultado", 2, preencher=True, largura=2.5)
            st.plotly_chart(gr.layout(fig, titulo, "x", altura=280), width="stretch")
            st.latex(formula)
    dual = op.DUAIS[tn]
    erro = float(np.max(np.abs(op.complemento_zadeh(inter)
                                - op.s_norma(dual)(op.complemento_zadeh(A), op.complemento_zadeh(B)))))
    st.info(f"**De Morgan.** O dual de {op.T_NORMAS[tn][0].lower()} em relação ao complemento de Zadeh "
            f"é {op.S_NORMAS[dual][0].lower()}: 1 − T(a, b) = S(1 − a, 1 − b). "
            f"Diferença máxima calculada nesta figura: {'zero' if erro < 1e-12 else f'{erro:.1e}'}.")
    st.caption("Ordem que vale sempre: produto drástico ≤ produto limitado ≤ produto ≤ mínimo "
               "e máximo ≤ soma probabilística ≤ soma limitada ≤ soma drástica.")

# --------------------------------------------------------------------------- 4
with aba4:
    c1, c2 = st.columns([1, 2])
    with c1:
        base = editor_mf("mod", "gaussmf", [1.5, 5.0], "Termo base (ex.: 'alto')")
        escolhidos = st.multiselect("Modificadores", list(op.MODIFICADORES),
                                    default=["muito", "mais_ou_menos"],
                                    format_func=lambda k: op.MODIFICADORES[k][0])
        xm = st.slider("x", 0.0, 10.0, 6.5, 0.05, key="xm")
    mu = base(X)
    with c2:
        fig = go.Figure()
        gr.curva(fig, X, mu, "termo base", 0, largura=2.5)
        for i, k in enumerate(escolhidos, 1):
            gr.curva(fig, X, op.MODIFICADORES[k][1](mu), op.MODIFICADORES[k][0], i)
        gr.linha_vertical(fig, xm)
        st.plotly_chart(gr.layout(fig, "Modificadores linguísticos", "x"), width="stretch")
    g = base.grau(xm)
    linhas = [f"- termo base: μ({num(xm)}) = {num(g, 3)}"]
    for k in escolhidos:
        linhas.append(f"- {op.MODIFICADORES[k][0]}: {num(float(op.MODIFICADORES[k][1](g)), 3)}")
    st.info("Modificadores transformam o grau de pertinência. 'Muito' concentra (o grau diminui, "
            "exceto onde é 0 ou 1) e 'mais ou menos' dilata (o grau aumenta).\n\n" + "\n".join(linhas))
