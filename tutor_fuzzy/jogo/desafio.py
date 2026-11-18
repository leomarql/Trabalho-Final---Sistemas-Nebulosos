"""Desafio do controlador: o jogador transforma o saber de um operador em regras nebulosas
e ajusta o controlador de uma caixa d'água, fase a fase.

Toda a física e toda a inferência vêm do mesmo código do Simulador de controle. As metas de
cada fase foram calibradas com simulações (ver `tests/test_jogo.py`).

Sinais: erro = referência − nível. Erro P quer dizer nível abaixo da referência (é preciso
abrir a válvula). Δerro = e(k) − e(k−1) = −(variação do nível): Δerro N quer dizer que o nível
está subindo, e Δerro P, que está descendo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from ..controle import controladores as ctl
from ..controle import plantas
from ..controle.simulacao import Simulacao, degraus, indices, simular

TERMOS = ctl.TERMOS_E                 # N, Z, P
SAIDAS = ctl.TERMOS_DU                # FR, FD, M, AD, AR
NOMES_SAIDA = ctl.NOMES_DU
NOMES_ERRO = {"N": "acima da referência", "Z": "perto da referência", "P": "abaixo da referência"}
NOMES_DERRO = {"N": "nível subindo", "Z": "nível parado", "P": "nível descendo"}

# Tabela de partida das fases 1 e 2: a coluna Δerro = Z vale para todas as colunas, ou seja,
# o controlador ainda não olha para a variação do erro.
TABELA_SO_ERRO = {(e, de): {"N": "FD", "Z": "M", "P": "AD"}[e] for e in TERMOS for de in TERMOS}
GANHOS_PADRAO = {"ke": 2.0, "kd": 10.0, "ks": 0.4, "largura_z": 1.0}
# a fase 3 começa com ganhos tímidos: o controlador funciona, mas perde para o PI
GANHOS_FASE3 = {"ke": 1.0, "kd": 10.0, "ks": 0.2, "largura_z": 1.0}
PI = (0.3, 0.05)


@dataclass(frozen=True)
class Estrela:
    texto: str
    cumpre: Callable[[dict, dict], bool]   # (índices, índices do PI ou {}) -> bool


@dataclass(frozen=True)
class Fase:
    numero: int
    titulo: str
    historia: str
    tarefa: str
    estrelas: tuple[Estrela, Estrela, Estrela]
    referencia: tuple[float, ...]
    regras_editaveis: str          # "coluna_z" (3 regras) ou "todas" (9 regras)
    ganhos_editaveis: bool
    usa_derro: bool
    vazamento_desde: int | None = None
    compara_pi: bool = False
    licao: str = ""
    duracao: int = 100

    @property
    def ref(self) -> np.ndarray:
        return degraus(list(self.referencia), self.duracao)


def _ok(ind):
    return not ind.get("instavel", True)


FASES: list[Fase] = [
    Fase(1, "O caderno do Seu Aurélio",
         "Por 30 anos, Seu Aurélio cuidou da caixa d'água de Vila Nebulosa sem fazer uma conta: "
         "\"nível baixo, abro a válvula; nível alto, fecho; no ponto, deixo como está\". Ele se "
         "aposentou e deixou só o caderno. Hoje o bairro precisa que a caixa chegue a 1 m, depois "
         "a 2 m e depois a 1,5 m.",
         "Traduza o caderno em três regras: o que fazer com a válvula quando o nível está abaixo, "
         "perto ou acima da referência.",
         (Estrela("o nível chega à referência (erro em regime ≤ 0,02 m)",
                  lambda i, p: _ok(i) and i["erro_regime_medio"] <= 0.02),
          Estrela("IAE ≤ 7,5", lambda i, p: _ok(i) and i["erro_regime_medio"] <= 0.02 and i["IAE"] <= 7.5),
          Estrela("IAE ≤ 7,0 (dica: quanto mais longe, mais rápido)",
                  lambda i, p: _ok(i) and i["erro_regime_medio"] <= 0.02 and i["IAE"] <= 7.0)),
         (1.0, 2.0, 1.5), "coluna_z", False, False,
         licao="Três regras em palavras já controlam o tanque, sem nenhum modelo matemático. Mas "
               "repare no gráfico: o nível passa da referência, porque as regras só olham para "
               "onde o nível está, e não para onde ele vai."),
    Fase(2, "Sem transbordar",
         "Funcionou, mas a caixa passou do ponto e a água saiu pelo ladrão. Relendo o caderno, "
         "você acha outra anotação: \"se o nível já está subindo depressa, alivio a válvula antes "
         "de chegar\". Agora o controlador também enxerga a variação do erro.",
         "Complete a tabela de 9 regras (erro × variação do erro) para chegar sem passar do ponto.",
         (Estrela("sobressinal ≤ 10 %", lambda i, p: _ok(i) and i["sobressinal_max_pct"] <= 10
                  and i["erro_regime_medio"] <= 0.02),
          Estrela("e IAE ≤ 5", lambda i, p: _ok(i) and i["sobressinal_max_pct"] <= 10
                  and i["erro_regime_medio"] <= 0.02 and i["IAE"] <= 5),
          Estrela("e IAE ≤ 4", lambda i, p: _ok(i) and i["sobressinal_max_pct"] <= 10
                  and i["erro_regime_medio"] <= 0.02 and i["IAE"] <= 4)),
         (1.0, 2.0, 1.5), "todas", False, True,
         licao="Com a variação do erro, o controlador antecipa: é a mesma ideia da ação derivativa "
               "de um PD, escrita em regras."),
    Fase(3, "Melhor que o PI?",
         "A prefeitura comprou um controlador PI e quer saber se vale a pena trocar. A válvula "
         "também é antiga: quanto mais ela mexe, mais rápido gasta. Mostre que o seu controlador "
         "nebuloso faz melhor, ajustando os ganhos.",
         "Ajuste ke, kd, ks e a largura do termo Z (e, se quiser, as regras) para vencer o PI.",
         (Estrela("IAE menor que o do PI, com sobressinal ≤ 5 %",
                  lambda i, p: _ok(i) and i["IAE"] < p["IAE"] and i["sobressinal_max_pct"] <= 5),
          Estrela("e variação total da válvula ≤ 1,5",
                  lambda i, p: _ok(i) and i["IAE"] < p["IAE"] and i["sobressinal_max_pct"] <= 5
                  and i["variacao_total_u"] <= 1.5),
          Estrela("e IAE ≤ 3,0",
                  lambda i, p: _ok(i) and i["IAE"] <= 3.0 and i["IAE"] < p["IAE"]
                  and i["sobressinal_max_pct"] <= 5 and i["variacao_total_u"] <= 1.5)),
         (1.0, 2.0, 1.5), "todas", True, True, compara_pi=True,
         licao="ke e kd decidem o que conta como erro \"grande\" para as regras; ks decide o "
               "tamanho do passo da válvula. Ganho demais faz a válvula chacoalhar."),
    Fase(4, "O cano rachado",
         "Em t = 175 s um cano da caixa racha e começa a vazar. Ninguém avisa o controlador. O "
         "bairro ainda precisa de 1 m, 2 m, 1,5 m e 2,5 m.",
         "Ajuste regras e ganhos para manter o nível mesmo com o vazamento, melhor que o PI.",
         (Estrela("IAE menor que o do PI, com sobressinal ≤ 10 %",
                  lambda i, p: _ok(i) and i["IAE"] < p["IAE"] and i["sobressinal_max_pct"] <= 10),
          Estrela("e sobressinal ≤ 2 % com IAE ≤ 6",
                  lambda i, p: _ok(i) and i["IAE"] < p["IAE"] and i["sobressinal_max_pct"] <= 2
                  and i["IAE"] <= 6),
          Estrela("e IAE ≤ 4,5",
                  lambda i, p: _ok(i) and i["IAE"] < p["IAE"] and i["sobressinal_max_pct"] <= 2
                  and i["IAE"] <= 4.5)),
         (1.0, 2.0, 1.5, 2.5), "todas", True, True, vazamento_desde=350, compara_pi=True,
         licao="Um controlador incremental corrige sozinho uma perturbação que ele não conhece: "
               "enquanto houver erro, as regras continuam mexendo na válvula."),
]


@dataclass
class Resultado:
    fase: int
    estrelas: int
    cumpridas: list[bool]
    indices: dict
    indices_pi: dict = field(default_factory=dict)
    sim: Simulacao | None = None
    sim_pi: Simulacao | None = None
    uso_regras: dict = field(default_factory=dict)   # (erro, Δerro) -> soma dos graus de disparo


def tabela_inicial(fase: Fase, anterior: dict | None = None) -> dict:
    """Fase 1: regras em branco. Fase 2: a coluna do meio da fase 1 copiada para todas as
    colunas. Fases 3 e 4: a tabela da fase anterior (ou a tabela padrão)."""
    if fase.numero == 1:
        return {(e, de): None for e in TERMOS for de in TERMOS}
    if fase.numero == 2:
        base = anterior if anterior and all(anterior.get((e, "Z")) for e in TERMOS) else TABELA_SO_ERRO
        return {(e, de): base[(e, "Z")] for e in TERMOS for de in TERMOS}
    if anterior and all(anterior.get(k) for k in ctl.TABELA_PADRAO):
        return dict(anterior)
    return dict(ctl.TABELA_PADRAO)


def ganhos_iniciais(fase: Fase, anteriores: dict | None = None) -> dict:
    if fase.numero == 3:
        return dict(GANHOS_FASE3)
    if fase.numero == 4 and anteriores:
        return dict(anteriores)
    return dict(GANHOS_PADRAO)


def _planta(fase: Fase):
    p = plantas.Tanque()
    if fase.vazamento_desde is not None:
        p.vazamento_desde = fase.vazamento_desde
    return p


def jogar(fase: Fase, tabela: dict, ganhos: dict | None = None) -> Resultado:
    """Simula o controlador do jogador na fase e conta as estrelas."""
    g = dict(GANHOS_PADRAO)
    if fase.ganhos_editaveis and ganhos:
        g.update(ganhos)
    if not fase.usa_derro:
        g["kd"] = 0.0
        tabela = {(e, de): tabela[(e, "Z")] for e in TERMOS for de in TERMOS}
    c = ctl.nebuloso_tanque(g["ke"], g["kd"], g["ks"], tabela, g["largura_z"])
    c.nome = "Seu controlador"
    sim = simular(_planta(fase), c, fase.ref, guardar_rastro=False)
    ind = indices(sim)
    sim_pi, ind_pi = None, {}
    if fase.compara_pi:
        sim_pi = simular(_planta(fase), ctl.ControladorPI(*PI), fase.ref, guardar_rastro=False)
        ind_pi = indices(sim_pi)
    cumpridas = [bool(e.cumpre(ind, ind_pi)) for e in fase.estrelas]
    estrelas = 0
    for c_ in cumpridas:  # as estrelas são cumulativas: a 2ª exige a 1ª
        if not c_:
            break
        estrelas += 1
    uso = {}
    if sim.disparos is not None and _ok(ind):
        soma = sim.disparos.sum(axis=0)
        chaves = [(e, de) for e in TERMOS for de in TERMOS]
        uso = {k: float(v) for k, v in zip(chaves, soma)}
    return Resultado(fase.numero, estrelas, cumpridas, ind, ind_pi, sim, sim_pi, uso)


def dica(fase: Fase, r: Resultado, tabela: dict, ganhos: dict | None = None) -> str:
    """Dica sem modelo de linguagem, a partir dos índices e das regras."""
    i = r.indices
    if i.get("instavel"):
        return "O nível disparou. Confira os sinais: erro P (nível abaixo) pede abrir a válvula."
    if tabela[("P", "Z")] in ("FR", "FD", "M") or tabela[("N", "Z")] in ("AR", "AD", "M"):
        return ("Releia o caderno: com o nível **abaixo** da referência (erro P) a válvula precisa "
                "**abrir**; com o nível **acima** (erro N), precisa **fechar**.")
    if tabela[("Z", "Z")] != "M":
        return ("Quando o nível já está **no ponto** (erro Z e sem variação), qualquer ação o tira "
                "de lá. A regra do meio deveria **manter** a válvula.")
    if i["erro_regime_medio"] > 0.02:
        return "O nível não para na referência. Olhe as regras do centro da tabela (erro Z)."
    if fase.numero == 1:
        if r.estrelas < 3:
            return ("Funciona! Para reduzir o IAE, seja mais firme quando o nível está longe: "
                    "abrir **rápido** quando está bem abaixo.")
        return "Três estrelas! Repare no gráfico: o nível passa do ponto. A fase 2 resolve isso."
    if i["sobressinal_max_pct"] > 10 or (fase.numero >= 3 and i["sobressinal_max_pct"] > 5):
        if fase.numero >= 3 and ganhos and ganhos.get("kd", 10) < 6:
            return "O nível passa do ponto. Aumente **kd** para o controlador antecipar a chegada."
        return ("O nível passa do ponto. Quando o erro ainda é P mas o nível já está **subindo** "
                "(Δerro N), a válvula não precisa mais abrir: experimente **manter** nessa regra. "
                "Faça o mesmo, ao contrário, para erro N com Δerro P. E use as regras de erro Z "
                "para frear: Z com Δerro N pede **fechar devagar**, Z com Δerro P pede **abrir "
                "devagar**.")
    if fase.compara_pi and r.indices_pi and i["IAE"] >= r.indices_pi["IAE"]:
        return ("Ainda mais lento que o PI. Aumente **ke** (o controlador passa a achar o erro "
                "\"grande\" mais cedo) ou **ks** (passos maiores na válvula).")
    if i["variacao_total_u"] > 1.5 and fase.numero == 3:
        return ("A válvula está mexendo demais. Diminua **ks** ou **kd**, ou alargue o termo Z, para "
                "o controlador ficar mais calmo perto da referência.")
    if r.estrelas < 3:
        return ("Falta pouco. Teste um ganho de cada vez e compare o IAE: em geral, **ke** maior "
                "deixa a resposta mais rápida, e **kd** segura o sobressinal.")
    return "Três estrelas! " + fase.licao


def dados_para_ia(fase: Fase, r: Resultado, tabela: dict, ganhos: dict | None) -> dict:
    """O que o modelo de linguagem recebe para dar uma dica: só números calculados."""
    def red(d):
        return {k: round(v, 3) if isinstance(v, float) else v for k, v in d.items() if k != "instavel"}
    return {
        "fase": f"{fase.numero}: {fase.titulo}", "tarefa": fase.tarefa,
        "metas": [e.texto for e in fase.estrelas], "metas_cumpridas": r.cumpridas,
        "estrelas": r.estrelas,
        "regras": {f"SE erro é {e} E variação do erro é {de}": f"{tabela[(e, de)]} ({NOMES_SAIDA[tabela[(e, de)]]})"
                   for e in TERMOS for de in (TERMOS if fase.usa_derro else ["Z"])},
        "ganhos": ({k: v for k, v in (ganhos or GANHOS_PADRAO).items()} if fase.ganhos_editaveis
                   else {**GANHOS_PADRAO, **({"kd": 0.0} if not fase.usa_derro else {})}),
        "indices_do_jogador": red(r.indices),
        **({"indices_do_PI": red(r.indices_pi)} if r.indices_pi else {}),
        "convencao": "erro = referência − nível; erro P = nível abaixo; Δerro N com erro P = nível subindo",
    }
