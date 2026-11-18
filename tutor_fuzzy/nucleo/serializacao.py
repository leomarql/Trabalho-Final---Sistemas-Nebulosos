"""Conversão entre sistemas e dicionários (JSON).

O gerador de exemplos pede ao LLM um sistema neste formato. Antes de executar,
o programa valida tudo (tipos de função, ordem dos parâmetros, universos,
regras que citam termos existentes). Nada que o LLM devolva é executado sem
passar por aqui.

Formato:
{
  "nome": "...", "tipo": "mamdani" | "sugeno",
  "entradas": [{"nome", "minimo", "maximo", "unidade"?, "termos": [{"nome", "tipo", "params"}]}],
  "saida":   {... mesma forma ...}             # só Mamdani
  "nome_saida": "..."                          # só Sugeno
  "regras": [{"se": [{"variavel", "termo", "negado"?}], "conector"?: "e"|"ou",
              "entao": "<termo>" | {"const": r, "<entrada>": p}, "peso"?: 1.0}],
  "operadores"?: {"e", "ou", "implicacao", "agregacao", "defuzzificacao"}
}
"""
from __future__ import annotations

from .pertinencia import FuncaoPertinencia
from .sistemas import SistemaMamdani, SistemaSugeno
from .variaveis import Antecedente, Regra, Termo, VariavelLinguistica


class ErroValidacao(ValueError):
    """Erro com a lista de problemas encontrados no dicionário."""

    def __init__(self, problemas: list[str]):
        self.problemas = problemas
        super().__init__("; ".join(problemas))


def _var_de_dict(d: dict, onde: str) -> VariavelLinguistica:
    try:
        termos = [Termo(str(t["nome"]), FuncaoPertinencia(str(t["tipo"]), list(t["params"])))
                  for t in d["termos"]]
        return VariavelLinguistica(str(d["nome"]), float(d["minimo"]), float(d["maximo"]),
                                   termos, str(d.get("unidade", "")))
    except KeyError as e:
        raise ErroValidacao([f"{onde}: falta o campo {e.args[0]!r}"]) from None
    except (TypeError, ValueError) as e:
        raise ErroValidacao([f"{onde}: {e}"]) from None


def sistema_de_dict(d: dict):
    if not isinstance(d, dict):
        raise ErroValidacao(["o sistema deve ser um objeto JSON"])
    problemas = []
    tipo = str(d.get("tipo", "mamdani")).lower()
    if tipo not in ("mamdani", "sugeno"):
        raise ErroValidacao([f"tipo deve ser 'mamdani' ou 'sugeno', não {tipo!r}"])
    entradas = []
    for i, e in enumerate(d.get("entradas") or [], 1):
        try:
            entradas.append(_var_de_dict(e, f"entrada {i}"))
        except ErroValidacao as err:
            problemas += err.problemas
    if not entradas and not problemas:
        problemas.append("o sistema precisa de pelo menos uma entrada")
    saida = None
    if tipo == "mamdani":
        try:
            saida = _var_de_dict(d.get("saida") or {}, "saída")
        except ErroValidacao as err:
            problemas += err.problemas
    regras = []
    for i, r in enumerate(d.get("regras") or [], 1):
        try:
            ants = [Antecedente(str(a["variavel"]), str(a["termo"]), bool(a.get("negado", False)))
                    for a in r["se"]]
            cons = r["entao"]
            if tipo == "sugeno":
                if not isinstance(cons, dict):
                    raise ValueError("no Sugeno 'entao' deve ser {'const': r, entrada: p}")
                cons = {str(k): float(v) for k, v in cons.items()}
            else:
                cons = str(cons)
            regras.append(Regra(ants, cons, str(r.get("conector", "e")).lower(),
                                float(r.get("peso", 1.0))))
        except KeyError as e:
            problemas.append(f"regra {i}: falta o campo {e.args[0]!r}")
        except (TypeError, ValueError) as e:
            problemas.append(f"regra {i}: {e}")
    if not regras and not problemas:
        problemas.append("o sistema precisa de pelo menos uma regra")
    if problemas:
        raise ErroValidacao(problemas)
    ops = dict(d.get("operadores") or {})
    try:
        if tipo == "mamdani":
            return SistemaMamdani(str(d.get("nome", "Sistema")), entradas, saida, regras,
                                  e=ops.get("e", "min"), ou=ops.get("ou", "max"),
                                  implicacao=ops.get("implicacao", "min"),
                                  agregacao=ops.get("agregacao", "max"),
                                  defuzzificacao=ops.get("defuzzificacao", "centroide"),
                                  descricao=str(d.get("descricao", "")))
        return SistemaSugeno(str(d.get("nome", "Sistema")), entradas, regras,
                             str(d.get("nome_saida", "saída")),
                             e=ops.get("e", "produto"), ou=ops.get("ou", "max"),
                             descricao=str(d.get("descricao", "")))
    except (KeyError, ValueError) as e:
        raise ErroValidacao([str(e).strip("'\"")]) from None


def sistema_para_dict(s) -> dict:
    def regra(r: Regra):
        return {"se": [{"variavel": a.variavel, "termo": a.termo, "negado": a.negado}
                       for a in r.antecedentes],
                "conector": r.conector, "entao": r.consequente, "peso": r.peso}

    d = {"nome": s.nome, "descricao": s.descricao, "tipo": s.tipo.lower(),
         "entradas": [v.para_dict() for v in s.entradas],
         "regras": [regra(r) for r in s.regras]}
    if isinstance(s, SistemaMamdani):
        d["saida"] = s.saida.para_dict()
        d["operadores"] = {"e": s.e, "ou": s.ou, "implicacao": s.implicacao,
                           "agregacao": s.agregacao, "defuzzificacao": s.defuzzificacao}
    else:
        d["nome_saida"] = s.nome_saida
        d["operadores"] = {"e": s.e, "ou": s.ou}
    return d
