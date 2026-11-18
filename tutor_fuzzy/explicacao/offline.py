"""Explicações geradas sem LLM, a partir do rastro do cálculo.

É o modo que funciona sem chave de API. Os textos são montados com os números
que o núcleo calculou, então são sempre corretos; o LLM, quando ligado, serve
para reescrever no nível do aluno e responder perguntas, com os mesmos números.
"""
from __future__ import annotations

from ..nucleo import defuzzificacao as dfz
from ..nucleo.operadores import S_NORMAS, T_NORMAS
from ..nucleo.sistemas import AGREGACOES, IMPLICACOES
from .formato import num

NIVEIS = ("iniciante", "avançado")


def _lista(itens: list[str]) -> str:
    if not itens:
        return ""
    if len(itens) == 1:
        return itens[0]
    return ", ".join(itens[:-1]) + " e " + itens[-1]


# ---------------------------------------------------------------------------
def explicar_mamdani(d: dict, nivel: str = "iniciante") -> dict[str, str]:
    """Recebe `ResultadoMamdani.para_dict()` e devolve um texto por passo."""
    cfg = d["configuracao"]
    passos = {}

    # 1. Fuzzificação
    linhas = []
    for var, graus in d["fuzzificacao"].items():
        x = d["entradas"][var]
        ativos = [f"**{t}** com grau {num(g)}" for t, g in graus.items() if g > 0]
        if ativos:
            linhas.append(f"- {var} = {num(x)} pertence a {_lista(ativos)}.")
        else:
            linhas.append(f"- {var} = {num(x)} não pertence a nenhum termo (todos os graus são 0).")
    intro = ("Cada valor numérico de entrada é convertido em graus de pertinência, um para cada "
             "termo linguístico da variável." if nivel == "iniciante" else
             "Fuzzificação: avaliamos μ_termo(x) para cada termo de cada entrada.")
    passos["fuzzificacao"] = intro + "\n\n" + "\n".join(linhas)

    # 2. Disparo das regras
    t_nome = T_NORMAS[cfg["E"]][0].lower()
    s_nome = S_NORMAS[cfg["OU"]][0].lower()
    linhas = []
    for r in d["regras"]:
        graus = [num(g["grau"]) for g in r["graus_antecedentes"]]
        if len(graus) == 1:
            calc = f"grau = {graus[0]}"
        else:
            op = t_nome if "E =" in r["operador"] else s_nome
            calc = f"{op}({'; '.join(graus)}) = {num(r['grau_antecedente'])}"
        if r["peso"] != 1:
            calc += f", vezes o peso {num(r['peso'])} = {num(r['grau_disparo'])}"
        neg = [g for g in r["graus_antecedentes"] if g["negado"]]
        obs = " (o NÃO usa o complemento 1 − μ)" if neg else ""
        linhas.append(f"- Regra {r['regra']}: {r['texto']} → {calc}{obs}")
    ativas = [r for r in d["regras"] if r["grau_disparo"] > 0]
    intro = (f"O **E** entre antecedentes usa o {t_nome} e o **OU** usa o {s_nome}. "
             f"Uma regra só contribui para a saída se o seu grau for maior que zero.")
    resumo = (f"\n\n{len(ativas)} de {len(d['regras'])} regras dispararam."
              if ativas else "\n\nNenhuma regra disparou.")
    passos["regras"] = intro + "\n\n" + "\n".join(linhas) + resumo

    # 3. Implicação
    if cfg["implicacao"] == "min":
        txt = ("Com a implicação de Mamdani (mínimo), o conjunto do consequente de cada regra é "
               "**cortado** na altura do grau de disparo.")
    else:
        txt = ("Com a implicação de Larsen (produto), o conjunto do consequente de cada regra é "
               "**escalado** (multiplicado) pelo grau de disparo, preservando o formato.")
    det = [f"regra {r['regra']} até {num(r['grau_disparo'])}" for r in ativas]
    if det:
        txt += " Aqui: " + _lista(det) + "."
    passos["implicacao"] = txt

    # 4. Agregação
    passos["agregacao"] = (
        f"Os conjuntos implicados são combinados num só pela agregação "
        f"({AGREGACOES[cfg['agregacao']].lower()}). O conjunto agregado tem altura "
        f"{num(d['altura_agregado'])}.")

    # 5. Defuzzificação
    df = d["defuzzificacao"]
    metodo = dfz.METODOS[df["metodo"]][0].lower()
    txt = (f"Pelo método {metodo}, a saída é **{df['variavel']} = {num(df['saida'])}**.")
    if nivel == "iniciante" and df["metodo"] == "centroide":
        txt += (" O centroide é o ponto de equilíbrio da área do conjunto agregado: "
                "regras com grau maior puxam o resultado para o seu lado.")
    outros = d.get("outros_metodos") or {}
    if outros and nivel == "avançado":
        comp = [f"{dfz.METODOS[m][0].split(' (')[0].lower()} = {num(v)}"
                for m, v in outros.items() if m != df["metodo"]]
        txt += " Para comparação: " + _lista(comp) + "."
    for a in d.get("avisos", []):
        txt += f"\n\n⚠️ {a}."
    passos["defuzzificacao"] = txt
    return passos


# ---------------------------------------------------------------------------
def explicar_sugeno(d: dict, nivel: str = "iniciante") -> dict[str, str]:
    cfg = d["configuracao"]
    passos = {}
    mam = explicar_mamdani({**d, "configuracao": {**cfg, "implicacao": "min", "agregacao": "max"},
                            "altura_agregado": 0, "defuzzificacao": {"metodo": "centroide",
                                                                      "saida": 0, "variavel": ""}},
                           nivel)
    passos["fuzzificacao"] = mam["fuzzificacao"]
    passos["regras"] = mam["regras"]
    linhas = []
    for r in d["regras"]:
        linhas.append(f"- Regra {r['regra']}: z = {num(r['z'])}, peso w = {num(r['grau_disparo'])}, "
                      f"peso normalizado = {num(r['w_normalizado'])}")
    intro = ("No modelo de Sugeno o consequente não é um conjunto nebuloso: cada regra calcula "
             "um número z com a sua função das entradas."
             + (" Por isso não há implicação, agregação nem defuzzificação por área."
                if nivel == "iniciante" else
                f" Sistema de ordem {cfg['ordem']} (consequente "
                f"{'constante' if cfg['ordem'] == 0 else 'linear'})."))
    passos["consequentes"] = intro + "\n\n" + "\n".join(linhas)
    if d["saida"] is None:
        passos["saida"] = "Nenhuma regra disparou, então a média ponderada não está definida."
    else:
        termos = " + ".join(f"{num(r['grau_disparo'])}·{num(r['z'])}"
                            for r in d["regras"] if r["grau_disparo"] > 0)
        passos["saida"] = (f"A saída é a média dos z ponderada pelos pesos: "
                           f"({termos}) / {num(d['soma_pesos'])} = "
                           f"**{d['variavel_saida']} = {num(d['saida'])}**.")
    return passos


# ---------------------------------------------------------------------------
def explicar_pertinencia(tipo: str, params: list[float], x: float, grau: float,
                         nome_termo: str = "A") -> str:
    p = [num(v) for v in params]
    if tipo == "trimf":
        a, b, c = params
        if grau == 0:
            pos = f"fora do suporte ({p[0]}, {p[2]})"
        elif x <= b:
            pos = f"na subida, entre a = {p[0]} e b = {p[1]}"
        else:
            pos = f"na descida, entre b = {p[1]} e c = {p[2]}"
        return (f"O triângulo começa em a = {p[0]}, tem o pico (grau 1) em b = {p[1]} e termina em "
                f"c = {p[2]}. O ponto x = {num(x)} está {pos}, então μ_{nome_termo}(x) = {num(grau)}.")
    if tipo == "trapmf":
        return (f"O trapézio sobe de a = {p[0]} até b = {p[1]}, fica em 1 até c = {p[2]} e desce até "
                f"d = {p[3]}. Em x = {num(x)}, μ_{nome_termo}(x) = {num(grau)}.")
    if tipo == "gaussmf":
        return (f"A gaussiana tem centro c = {p[1]} e largura σ = {p[0]}. Ela nunca chega a zero, "
                f"mas fica pequena longe do centro. Em x = {num(x)}, μ_{nome_termo}(x) = {num(grau)}.")
    if tipo == "gbellmf":
        return (f"A sino generalizada tem centro c = {p[2]}, meia largura a = {p[0]} (em x = c ± a o grau "
                f"é 0,5) e inclinação b = {p[1]}. Em x = {num(x)}, μ_{nome_termo}(x) = {num(grau)}.")
    if tipo == "sigmf":
        return (f"A sigmoide passa por 0,5 em c = {p[1]}; a = {p[0]} controla a inclinação "
                f"({'crescente' if params[0] > 0 else 'decrescente'}). Em x = {num(x)}, "
                f"μ_{nome_termo}(x) = {num(grau)}.")
    return f"Em x = {num(x)}, μ_{nome_termo}(x) = {num(grau)}."
