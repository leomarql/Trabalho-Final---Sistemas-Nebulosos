"""Gerador de exemplos: o LLM propõe um sistema nebuloso em JSON, o programa
valida e executa. Se a validação falhar, os erros voltam para o modelo corrigir
(até `tentativas` vezes). No modo offline, usa modelos prontos já validados."""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field

from ..nucleo.serializacao import ErroValidacao, sistema_de_dict
from .provedores import Provedor, ProvedorOffline

INSTRUCOES = """Crie um sistema de inferência nebulosa didático para o tema: "{tema}".
Tipo: {tipo}.

Responda APENAS com um objeto JSON válido (sem comentários), neste formato:
{{
  "nome": "nome curto",
  "descricao": "uma frase sobre o problema",
  "tipo": "{tipo_json}",
  "entradas": [
    {{"nome": "...", "minimo": 0, "maximo": 10, "unidade": "...",
      "termos": [{{"nome": "...", "tipo": "trimf", "params": [a, b, c]}}, ...]}}
  ],
  {saida}
  "regras": [
    {{"se": [{{"variavel": "...", "termo": "..."}}, {{"variavel": "...", "termo": "..."}}],
      "conector": "e", "entao": {entao}}}
  ],
  "valores_exemplo": {{"<entrada>": valor, ...}}
}}

Regras obrigatórias:
- 1 ou 2 entradas, cada uma com 3 termos; entre 3 e 9 regras.
- Tipos de função permitidos e ordem dos parâmetros: trimf [a, b, c] com a <= b <= c;
  trapmf [a, b, c, d] com a <= b <= c <= d; gaussmf [sigma, c] com sigma > 0.
- Os termos de cada variável devem cobrir todo o universo [minimo, maximo] e se sobrepor.
- As regras só podem citar variáveis e termos definidos acima, com os nomes exatos.
- Nomes de variáveis e termos em português, sem abreviações obscuras.
- valores_exemplo deve ficar dentro dos universos."""

SAIDA_MAMDANI = ('"saida": {"nome": "...", "minimo": 0, "maximo": 100, "unidade": "...", '
                 '"termos": [...mesmo formato...]},')
SAIDA_SUGENO = '"nome_saida": "...",'


@dataclass
class ResultadoGeracao:
    sistema: object | None
    dados: dict | None
    tentativas: list[dict] = field(default_factory=list)  # [{"resposta", "problemas"}]
    offline: bool = False

    @property
    def ok(self) -> bool:
        return self.sistema is not None


def extrair_json(texto: str) -> dict:
    """Pega o primeiro objeto JSON do texto (aceita bloco ```json)."""
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", texto, re.S)
    bruto = m.group(1) if m else texto[texto.find("{"): texto.rfind("}") + 1]
    if not bruto:
        raise ValueError("a resposta não contém um objeto JSON")
    return json.loads(bruto)


def validar(dados: dict):
    """Constrói o sistema e testa uma inferência com os valores de exemplo."""
    s = sistema_de_dict(dados)
    exemplo = dados.get("valores_exemplo") or {}
    valores = {}
    for v in s.entradas:
        x = exemplo.get(v.nome, (v.minimo + v.maximo) / 2)
        try:
            x = float(x)
        except (TypeError, ValueError):
            x = (v.minimo + v.maximo) / 2
        valores[v.nome] = min(max(x, v.minimo), v.maximo)
    dados["valores_exemplo"] = valores
    s.inferir(valores)
    return s


def gerar(provedor: Provedor, tema: str, tipo: str = "mamdani", tentativas: int = 3) -> ResultadoGeracao:
    if isinstance(provedor, ProvedorOffline):
        return gerar_offline(tema, tipo)
    tipo = tipo.lower()
    pedido = INSTRUCOES.format(
        tema=tema, tipo="Mamdani" if tipo == "mamdani" else "Sugeno de 1ª ordem",
        tipo_json=tipo, saida=SAIDA_MAMDANI if tipo == "mamdani" else SAIDA_SUGENO,
        entao='"<termo da saída>"' if tipo == "mamdani" else '{"const": r, "<entrada>": p}')
    sistema_msg = ("Você projeta sistemas nebulosos didáticos para alunos de graduação em "
                   "engenharia. Responda só com JSON.")
    mensagens = [{"role": "user", "content": pedido}]
    res = ResultadoGeracao(None, None)
    for _ in range(tentativas):
        resposta = provedor.texto(sistema_msg, mensagens, max_tokens=4000)
        try:
            dados = extrair_json(resposta)
            s = validar(dados)
            res.tentativas.append({"resposta": resposta, "problemas": []})
            res.sistema, res.dados = s, dados
            return res
        except ErroValidacao as e:
            problemas = e.problemas
        except (ValueError, KeyError, TypeError) as e:
            problemas = [f"JSON inválido: {e}"]
        res.tentativas.append({"resposta": resposta, "problemas": problemas})
        mensagens += [{"role": "assistant", "content": resposta},
                      {"role": "user", "content": "O programa rejeitou o sistema por estes motivos:\n- "
                       + "\n- ".join(problemas) + "\nCorrija e responda de novo só com o JSON completo."}]
    return res


# ---------------------------------------------------------------------------
def _t(nome, tipo, params):
    return {"nome": nome, "tipo": tipo, "params": params}


MODELOS_OFFLINE = {
    "irrigação": {
        "nome": "Irrigação", "tipo": "mamdani",
        "descricao": "Tempo de irrigação a partir da umidade do solo e da temperatura.",
        "palavras": ["irrigacao", "agua", "solo", "planta", "jardim", "agricultura", "estufa"],
        "entradas": [
            {"nome": "umidade do solo", "minimo": 0, "maximo": 100, "unidade": "%",
             "termos": [_t("seco", "trapmf", [0, 0, 20, 40]), _t("úmido", "trimf", [25, 50, 75]),
                        _t("encharcado", "trapmf", [60, 80, 100, 100])]},
            {"nome": "temperatura", "minimo": 0, "maximo": 45, "unidade": "°C",
             "termos": [_t("fria", "trapmf", [0, 0, 10, 20]), _t("amena", "trimf", [12, 22, 32]),
                        _t("quente", "trapmf", [25, 35, 45, 45])]}],
        "saida": {"nome": "tempo de irrigação", "minimo": 0, "maximo": 60, "unidade": "min",
                  "termos": [_t("curto", "trimf", [0, 0, 20]), _t("médio", "trimf", [10, 30, 50]),
                             _t("longo", "trimf", [40, 60, 60])]},
        "regras": [
            {"se": [{"variavel": "umidade do solo", "termo": "encharcado"}], "entao": "curto"},
            {"se": [{"variavel": "umidade do solo", "termo": "úmido"},
                    {"variavel": "temperatura", "termo": "fria"}], "entao": "curto"},
            {"se": [{"variavel": "umidade do solo", "termo": "úmido"},
                    {"variavel": "temperatura", "termo": "amena"}], "entao": "médio"},
            {"se": [{"variavel": "umidade do solo", "termo": "úmido"},
                    {"variavel": "temperatura", "termo": "quente"}], "entao": "médio"},
            {"se": [{"variavel": "umidade do solo", "termo": "seco"},
                    {"variavel": "temperatura", "termo": "fria"}], "entao": "médio"},
            {"se": [{"variavel": "umidade do solo", "termo": "seco"},
                    {"variavel": "temperatura", "termo": "fria", "negado": True}], "entao": "longo"}],
        "valores_exemplo": {"umidade do solo": 30, "temperatura": 30}},
    "frenagem": {
        "nome": "Frenagem automática", "tipo": "mamdani",
        "descricao": "Força de frenagem a partir da distância ao obstáculo e da velocidade.",
        "palavras": ["freio", "frenagem", "carro", "veiculo", "transito", "velocidade", "automovel",
                     "distancia"],
        "entradas": [
            {"nome": "distância", "minimo": 0, "maximo": 100, "unidade": "m",
             "termos": [_t("perto", "trapmf", [0, 0, 15, 40]), _t("média", "trimf", [20, 45, 70]),
                        _t("longe", "trapmf", [50, 75, 100, 100])]},
            {"nome": "velocidade", "minimo": 0, "maximo": 120, "unidade": "km/h",
             "termos": [_t("baixa", "trapmf", [0, 0, 20, 50]), _t("média", "trimf", [30, 60, 90]),
                        _t("alta", "trapmf", [70, 100, 120, 120])]}],
        "saida": {"nome": "força de frenagem", "minimo": 0, "maximo": 100, "unidade": "%",
                  "termos": [_t("leve", "trimf", [0, 0, 40]), _t("moderada", "trimf", [20, 50, 80]),
                             _t("forte", "trimf", [60, 100, 100])]},
        "regras": [
            {"se": [{"variavel": "distância", "termo": "longe"}], "entao": "leve"},
            {"se": [{"variavel": "distância", "termo": "média"},
                    {"variavel": "velocidade", "termo": "baixa"}], "entao": "leve"},
            {"se": [{"variavel": "distância", "termo": "média"},
                    {"variavel": "velocidade", "termo": "média"}], "entao": "moderada"},
            {"se": [{"variavel": "distância", "termo": "média"},
                    {"variavel": "velocidade", "termo": "alta"}], "entao": "forte"},
            {"se": [{"variavel": "distância", "termo": "perto"},
                    {"variavel": "velocidade", "termo": "baixa"}], "entao": "moderada"},
            {"se": [{"variavel": "distância", "termo": "perto"},
                    {"variavel": "velocidade", "termo": "baixa", "negado": True}], "entao": "forte"}],
        "valores_exemplo": {"distância": 35, "velocidade": 80}},
    "crédito": {
        "nome": "Limite de crédito", "tipo": "sugeno", "nome_saida": "limite (R$ mil)",
        "descricao": "Limite de crédito a partir da renda e do histórico de pagamentos.",
        "palavras": ["credito", "banco", "renda", "financa", "emprestimo", "dinheiro", "economia"],
        "entradas": [
            {"nome": "renda", "minimo": 0, "maximo": 20, "unidade": "R$ mil",
             "termos": [_t("baixa", "trapmf", [0, 0, 3, 7]), _t("média", "trimf", [4, 8, 12]),
                        _t("alta", "trapmf", [9, 14, 20, 20])]},
            {"nome": "histórico", "minimo": 0, "maximo": 10, "unidade": "nota",
             "termos": [_t("ruim", "trapmf", [0, 0, 2, 5]), _t("regular", "trimf", [3, 5, 7]),
                        _t("bom", "trapmf", [5, 8, 10, 10])]}],
        "regras": [
            {"se": [{"variavel": "histórico", "termo": "ruim"}], "entao": {"const": 0.5}},
            {"se": [{"variavel": "histórico", "termo": "regular"}], "entao": {"const": 0, "renda": 0.5}},
            {"se": [{"variavel": "histórico", "termo": "bom"},
                    {"variavel": "renda", "termo": "baixa"}], "entao": {"const": 1, "renda": 0.8}},
            {"se": [{"variavel": "histórico", "termo": "bom"},
                    {"variavel": "renda", "termo": "baixa", "negado": True}],
             "entao": {"const": 2, "renda": 1.5}}],
        "valores_exemplo": {"renda": 9, "histórico": 7}},
}


def _norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def gerar_offline(tema: str, tipo: str = "mamdani") -> ResultadoGeracao:
    t = _norm(tema)
    candidatos = [m for m in MODELOS_OFFLINE.values() if m["tipo"] == tipo.lower()] or \
        list(MODELOS_OFFLINE.values())
    melhor = max(candidatos, key=lambda m: sum(p in t for p in m["palavras"]))
    dados = json.loads(json.dumps({k: v for k, v in melhor.items() if k != "palavras"},
                                  ensure_ascii=False))
    s = validar(dados)
    return ResultadoGeracao(s, dados, [], offline=True)
