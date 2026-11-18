import json

import pandas as pd
import streamlit as st

from tutor_fuzzy.controle import controladores as ctl
from tutor_fuzzy.controle import plantas
from tutor_fuzzy.controle.simulacao import degraus, indices, simular
from tutor_fuzzy.explicacao import explicar_mamdani
from tutor_fuzzy.explicacao.formato import num
from tutor_fuzzy.llm import prompts
from tutor_fuzzy.llm.provedores import ProvedorOffline
from tutor_fuzzy.ui import graficos as gr
from tutor_fuzzy.ui.ia import explicar_rastro, ia_da_pagina

st.title("Simulador de controle nebuloso")
provedor, nivel_ia = ia_da_pagina()
st.markdown("Compare um controlador nebuloso com controladores clássicos e veja, instante por "
            "instante, quais regras estão agindo e por quê.")

PLANTAS = {"Tanque de nível": plantas.Tanque, "Processo do EC3": plantas.ProcessoEC3}
nome_planta = st.radio("Processo", list(PLANTAS), horizontal=True)
planta = PLANTAS[nome_planta]()
st.caption(planta.descricao)

c1, c2 = st.columns([1, 2])
controladores = []
with c1:
    if nome_planta == "Tanque de nível":
        st.markdown("**Nebuloso PD incremental**  \n"
                    "u(k) = u(k−1) + ks · FLC(ke · e, kd · Δe)")
        ke = st.slider("ke (ganho do erro)", 0.5, 8.0, 2.0, 0.5)
        kd = st.slider("kd (ganho da variação do erro)", 0.0, 40.0, 10.0, 1.0)
        ks = st.slider("ks (ganho da saída)", 0.02, 1.0, 0.4, 0.02)
        controladores.append(ctl.nebuloso_tanque(ke, kd, ks))
        if st.checkbox("Comparar com PI clássico", True):
            controladores.append(ctl.ControladorPI(0.3, 0.05))
        if st.checkbox("Comparar com liga-desliga", False):
            controladores.append(ctl.ControladorOnOff(0.02))
        ref = degraus([1.0, 2.0, 1.5, 2.5], 100)
        if st.checkbox("Abrir um vazamento em t = 175 s"):
            planta.vazamento_desde = 350
    else:
        tipo = st.radio("Tipo", ["integral", "P"], horizontal=True,
                        help="Integral: u(k) = u(k−1) + ks·FLC(ke·e). P: u(k) = ks·FLC(ke·e).")
        padrao = (0.1, 0.1) if tipo == "integral" else (0.5, 0.3)
        ke = st.slider("ke", 0.05, 1.0, padrao[0], 0.05, key=f"ke_{tipo}")
        ks = st.slider("ks", 0.01, 0.5, padrao[1], 0.01, key=f"ks_{tipo}")
        controladores.append(ctl.nebuloso_ec3(ke, ks, tipo == "integral"))
        ref = degraus([5, -4, 3, -2, 1], 80)[2:]
        st.caption("Valores padrão: os ganhos encontrados no EC3 (integral: ke = 0,1 e ks = 0,1; "
                   "P: ke = 0,5 e ks = 0,3).")

sims = [simular(planta, c, ref, u0=0.0 if nome_planta != "Tanque de nível" else None)
        for c in controladores]
fuzzy = sims[0]
t_nome = "t (s)" if planta.unidade_t == "s" else "k"

with c2:
    dt = planta.dt
    t_max = float(fuzzy.t[-1])
    padrao_t = 52.0 if nome_planta == "Tanque de nível" else 80.0
    tk = st.slider(f"Instante para inspecionar ({t_nome})", 0.0, t_max, padrao_t, float(dt),
                   help="Arraste para ver o que o controlador nebuloso decidiu em cada instante.")
    k = int(round(tk / dt))
    st.plotly_chart(gr.resposta(sims, y_nome=planta.y_nome, t_nome=t_nome, marcar_t=tk), width="stretch")
    st.plotly_chart(gr.acao(sims, planta.u_nome, t_nome, tk), width="stretch")

# --------------------------------------------------------------------------- índices
linhas = []
for s in sims:
    ind = indices(s)
    if ind.get("instavel"):
        linhas.append({"Controlador": s.nome_controlador, "IAE": "instável"})
        continue
    linhas.append({"Controlador": s.nome_controlador, "IAE": round(ind["IAE"], 2),
                   "Sobressinal máx. (%)": round(ind["sobressinal_max_pct"], 1),
                   f"Acomodação máx. ({planta.unidade_t})": round(ind["tempo_acomodacao_max"], 1),
                   "Erro em regime": round(ind["erro_regime_medio"], 3),
                   "Variação total de u": round(ind["variacao_total_u"], 2)})
st.subheader("Desempenho")
st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")
st.caption("IAE: integral do erro absoluto (menor é melhor). A variação total de u mede o "
           "desgaste do atuador: o liga-desliga é simples, mas chaveia o tempo todo.")

# --------------------------------------------------------------------------- regras
flc = controladores[0].flc
nomes = [f"R{i}: {r.texto_antecedente().replace('SE ', '')} → {r.consequente}"
         for i, r in enumerate(flc.regras, 1)]
st.subheader("O que o controlador nebuloso fez")
st.plotly_chart(gr.mapa_regras(fuzzy, nomes, t_nome, tk), width="stretch")

if k < len(fuzzy.rastros):
    d = fuzzy.rastros[k]
    e_k, u_k = fuzzy.e[k], fuzzy.u[k]
    st.markdown(f"**Instante {t_nome.split()[0]} = {num(tk)}:** erro = {num(e_k, 3)}, "
                f"ação aplicada = {num(u_k, 3)}.")
    textos = explicar_mamdani(d, "iniciante")
    a, b = st.columns(2)
    with a:
        st.markdown(textos["fuzzificacao"])
    with b:
        ativas = [r for r in d["regras"] if r["grau_disparo"] > 0]
        st.markdown("**Regras ativas neste instante**\n\n" + "\n".join(
            f"- R{r['regra']} com grau {num(r['grau_disparo'], 3)}: {r['texto']}" for r in ativas))
        saida = d["defuzzificacao"]["saida"]
        st.markdown(f"A saída do controlador nebuloso foi {num(saida, 3)} (normalizada). "
                    + ("Como ele é incremental, isso é somado à ação anterior depois de "
                       "multiplicado por ks." if controladores[0].incremental else
                       "Multiplicada por ks, ela é a própria ação de controle."))
    # ---------------------------------------------------------------- explicação pela IA
    dados = {"processo": nome_planta, "controlador": d["sistema"],
             "ganhos": {"ke": ke, "ks": ks, **({"kd": kd} if nome_planta == "Tanque de nível" else {})},
             "instante": round(float(tk), 3), "erro": round(float(e_k), 3),
             "acao_aplicada": round(float(u_k), 3),
             "incremental": bool(controladores[0].incremental), "inferencia_no_instante": d,
             "indices_de_desempenho": linhas}
    chave_exp = (nome_planta, json.dumps(dados, sort_keys=True, default=str), provedor.nome, nivel_ia)
    if isinstance(provedor, ProvedorOffline):
        st.caption("Para uma explicação deste instante escrita pela IA, configure um modelo de "
                   "linguagem na barra lateral.")
    elif st.button(f"Explicar este instante com {provedor.nome}"):
        with st.container(border=True):
            texto = explicar_rastro(provedor, dados, nivel_ia, pedido=prompts.pedido_explicacao_controle(dados),
                                    origem="Simulador de controle",
                                    descricao=f"Explicar o instante {num(tk)} da simulação ({nome_planta})")
        if texto:
            st.session_state["exp_ia_controle"] = (chave_exp, texto)
    elif st.session_state.get("exp_ia_controle", (None,))[0] == chave_exp:
        with st.container(border=True):
            st.markdown(st.session_state["exp_ia_controle"][1])

    if nome_planta == "Tanque de nível":
        with st.expander("Tabela de regras do controlador"):
            tab = pd.DataFrame(
                [[ctl.NOMES_DU[ctl.TABELA_PADRAO[(e, de)]] for de in ctl.TERMOS_E] for e in ctl.TERMOS_E],
                index=[f"erro {t}" for t in ctl.TERMOS_E],
                columns=[f"Δerro {t}" for t in ctl.TERMOS_E])
            st.dataframe(tab, width="stretch")
            st.caption("Erro positivo significa nível abaixo da referência: é preciso abrir a válvula.")
