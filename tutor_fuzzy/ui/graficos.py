"""Gráficos Plotly usados pelas páginas. Cores categóricas em ordem fixa."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

CORES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
CINZA = "#8a8984"
DESTAQUE = "#e34948"


def cor(i: int) -> str:
    return CORES[i % len(CORES)]


def rgba(hex_cor: str, alfa: float) -> str:
    h = hex_cor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alfa})"


def layout(fig: go.Figure, titulo: str = "", x: str = "", y: str = "μ(x)", altura: int = 320,
           y01: bool = True) -> go.Figure:
    fig.update_layout(
        title=dict(text=titulo, x=0, font=dict(size=14)), height=altura,
        margin=dict(l=10, r=10, t=40 if titulo else 10, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=1, xanchor="right"),
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(title=x, showgrid=False, zeroline=False)
    fig.update_yaxes(title=y, gridcolor=rgba(CINZA, 0.25), zeroline=False)
    if y01:
        fig.update_yaxes(range=[-0.02, 1.08])
    return fig


def curva(fig, x, mu, nome, i, preencher=False, tracejado=False, largura=2):
    fig.add_trace(go.Scatter(
        x=x, y=mu, name=nome, mode="lines",
        line=dict(color=cor(i), width=largura, dash="dash" if tracejado else None),
        fill="tozeroy" if preencher else None,
        fillcolor=rgba(cor(i), 0.18) if preencher else None,
        hovertemplate=f"{nome}: %{{y:.3f}}<extra></extra>"))
    return fig


def linha_vertical(fig, x, texto="", cor_linha=DESTAQUE):
    fig.add_vline(x=x, line=dict(color=cor_linha, width=1.5, dash="dot"),
                  annotation_text=texto, annotation_position="top")
    return fig


def variavel(var, valor=None, n=501, titulo=None, destacar=None):
    """Todos os termos de uma variável linguística, com o valor atual marcado."""
    x = var.universo(n)
    fig = go.Figure()
    for i, t in enumerate(var.termos):
        curva(fig, x, t.mf(x), t.nome, i, preencher=destacar is not None and t.nome in destacar)
    if valor is not None:
        linha_vertical(fig, valor)
        for i, t in enumerate(var.termos):
            g = t.mf.grau(valor)
            if g > 0:
                fig.add_trace(go.Scatter(x=[valor], y=[g], mode="markers", showlegend=False,
                                         marker=dict(size=9, color=cor(i),
                                                     line=dict(width=2, color="white")),
                                         hovertemplate=f"μ_{t.nome} = {g:.3f}<extra></extra>"))
    unidade = f" ({var.unidade})" if var.unidade else ""
    if titulo is None:
        titulo = var.nome if valor is None else f"{var.nome} = {valor:g}{unidade}"
    return layout(fig, titulo, var.nome + unidade)


def agregado(res, saida_var, metodos_extra: dict | None = None):
    y = res.universo
    fig = go.Figure()
    for i, t in enumerate(saida_var.termos):
        fig.add_trace(go.Scatter(x=y, y=t.mf(y), mode="lines", name=t.nome,
                                 line=dict(color=cor(i), width=1, dash="dot"),
                                 hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=y, y=res.agregado, mode="lines", name="agregado",
                             line=dict(color=CORES[0], width=2.5), fill="tozeroy",
                             fillcolor=rgba(CORES[0], 0.25),
                             hovertemplate="μ agregado: %{y:.3f}<extra></extra>"))
    linha_vertical(fig, res.saida, f"saída = {res.saida:.2f}".replace(".", ","))
    if metodos_extra:
        for nome, v in metodos_extra.items():
            fig.add_vline(x=v, line=dict(color=CINZA, width=1, dash="dash"),
                          annotation_text=nome, annotation_position="bottom right",
                          annotation_font_size=10)
    return layout(fig, "Conjunto agregado e defuzzificação", saida_var.nome)


def superficie(xs, ys, z, nx, ny, nz):
    fig = go.Figure(go.Surface(x=xs, y=ys, z=z, colorscale="Blues", showscale=False,
                               hovertemplate=f"{nx}=%{{x:.2f}}<br>{ny}=%{{y:.2f}}<br>{nz}=%{{z:.2f}}<extra></extra>"))
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0),
                      paper_bgcolor="rgba(0,0,0,0)",
                      scene=dict(xaxis_title=nx, yaxis_title=ny, zaxis_title=nz))
    return fig


def curva_controle(xs, ys, nx, ny, x_atual=None):
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=CORES[0], width=2),
                               hovertemplate=f"{nx}=%{{x:.2f}}<br>{ny}=%{{y:.3f}}<extra></extra>",
                               name=ny))
    if x_atual is not None:
        linha_vertical(fig, x_atual)
    return layout(fig, "Curva entrada-saída", nx, ny, y01=False)


def resposta(sims, titulo="Saída do processo", y_nome="y", t_nome="t", marcar_t=None):
    fig = go.Figure()
    s0 = sims[0]
    fig.add_trace(go.Scatter(x=s0.t, y=s0.ref, name="referência", mode="lines",
                             line=dict(color=CINZA, width=1.5, dash="dash", shape="hv")))
    for i, s in enumerate(sims):
        fig.add_trace(go.Scatter(x=s.t, y=s.y, name=s.nome_controlador, mode="lines",
                                 line=dict(color=cor(i), width=2)))
    if marcar_t is not None:
        linha_vertical(fig, marcar_t)
    return layout(fig, titulo, t_nome, y_nome, altura=340, y01=False)


def acao(sims, u_nome="u", t_nome="t", marcar_t=None):
    fig = go.Figure()
    for i, s in enumerate(sims):
        fig.add_trace(go.Scatter(x=s.t, y=s.u, name=s.nome_controlador, mode="lines",
                                 line=dict(color=cor(i), width=1.5, shape="hv")))
    if marcar_t is not None:
        linha_vertical(fig, marcar_t)
    return layout(fig, "Ação de controle", t_nome, u_nome, altura=240, y01=False)


def mapa_regras(sim, nomes_regras, t_nome="t", marcar_t=None):
    fig = go.Figure(go.Heatmap(
        z=sim.disparos.T, x=sim.t, y=nomes_regras, zmin=0, zmax=1,
        colorscale=[[0, rgba(CORES[0], 0.0)], [1, rgba(CORES[0], 1.0)]],
        colorbar=dict(title="grau", thickness=10),
        hovertemplate="%{y}<br>t=%{x}<br>grau=%{z:.3f}<extra></extra>"))
    if marcar_t is not None:
        linha_vertical(fig, marcar_t)
    fig = layout(fig, "Regras ativas ao longo do tempo", t_nome, "", altura=60 + 26 * len(nomes_regras),
                 y01=False)
    fig.update_layout(hovermode="closest")
    fig.update_yaxes(autorange="reversed")
    return fig
