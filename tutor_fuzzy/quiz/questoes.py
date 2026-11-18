"""Quiz: questões numéricas geradas com parâmetros sorteados e questões conceituais.

A resposta de toda questão numérica é calculada pelo núcleo (o mesmo código coberto
pelos checkpoints), nunca escrita à mão. A explicação mostra a conta com os números
da questão, para o aluno ver onde errou.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

import numpy as np

from ..explicacao.formato import num
from ..nucleo import operadores as op
from ..nucleo.defuzzificacao import centroide
from ..nucleo.pertinencia import gaussmf, trapmf, trimf
from ..nucleo.relacoes import composicao

TOLERANCIA = 0.01  # aceita a resposta arredondada ou truncada em duas casas


@dataclass
class Questao:
    tema: str
    enunciado: str
    tipo: str                      # "numero" ou "escolha"
    resposta: float | int          # valor (numero) ou índice da opção correta (escolha)
    explicacao: str
    opcoes: list[str] = field(default_factory=list)
    fonte: str = ""
    dados: dict = field(default_factory=dict)  # números da questão, para conferir textos da IA
    tolerancia: float = TOLERANCIA

    def corrigir(self, entrada) -> bool | None:
        """True/False; None quando a entrada está vazia ou não é um número."""
        if self.tipo == "escolha":
            return None if entrada is None else int(entrada) == int(self.resposta)
        v = ler_numero(entrada)
        if v is None:
            return None
        return abs(v - float(self.resposta)) <= self.tolerancia + 1e-9

    def resposta_texto(self) -> str:
        if self.tipo == "escolha":
            return self.opcoes[int(self.resposta)]
        return num(self.resposta, 3)


def ler_numero(s) -> float | None:
    """Aceita '0,45', '0.45', ' 1 ' e frações simples como '2/3'."""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    s = str(s).strip().replace(" ", "").replace(",", ".")
    if not s:
        return None
    m = re.fullmatch(r"([-+]?\d*\.?\d+)/([-+]?\d*\.?\d+)", s)
    try:
        if m:
            return float(m.group(1)) / float(m.group(2))
        return float(s)
    except (ValueError, ZeroDivisionError):
        return None


def _g(rng: random.Random, valores) -> float:
    return rng.choice(list(valores))


_GRAUS = [round(0.1 * i, 1) for i in range(1, 10)]
_DUAS_CASAS = "Responda com duas casas decimais."


# --------------------------------------------------------------------------- pertinência
def q_triangular(rng: random.Random) -> Questao:
    a = rng.randint(0, 4)
    b = a + rng.randint(2, 4)
    c = b + rng.randint(2, 5)
    x = _g(rng, [v / 2 for v in range(2 * a + 1, 2 * c) if v != 2 * b])
    mu = float(trimf(x, [a, b, c]))
    if x < b:
        conta = f"(x − a)/(b − a) = ({num(x)} − {a})/({b} − {a}) = {num(mu, 3)}"
        lado = "subida"
    else:
        conta = f"(c − x)/(c − b) = ({c} − {num(x)})/({c} − {b}) = {num(mu, 3)}"
        lado = "descida"
    return Questao(
        "Funções de pertinência",
        f"Seja A = trimf(x; {a}, {b}, {c}). Quanto vale μ_A({num(x)})? {_DUAS_CASAS}",
        "numero", mu,
        f"x = {num(x)} está na {lado} do triângulo (entre {a if x < b else b} e {b if x < b else c}), "
        f"então μ_A(x) = {conta}.",
        fonte="Slides Conjuntos Nebulosos; Jang, seção 2.4",
        dados={"a": a, "b": b, "c": c, "x": x, "mu": mu})


def q_trapezoidal(rng: random.Random) -> Questao:
    a = rng.randint(0, 3)
    b = a + rng.randint(1, 3)
    c = b + rng.randint(1, 3)
    d = c + rng.randint(1, 4)
    pontos = [v / 2 for v in range(2 * a + 1, 2 * d)]
    x = _g(rng, pontos)
    mu = float(trapmf(x, [a, b, c, d]))
    if x < b:
        conta = f"está na subida: (x − a)/(b − a) = ({num(x)} − {a})/({b} − {a}) = {num(mu, 3)}"
    elif x <= c:
        conta = f"está no patamar entre b = {b} e c = {c}, onde μ = 1"
    else:
        conta = f"está na descida: (d − x)/(d − c) = ({d} − {num(x)})/({d} − {c}) = {num(mu, 3)}"
    return Questao(
        "Funções de pertinência",
        f"Seja A = trapmf(x; {a}, {b}, {c}, {d}). Quanto vale μ_A({num(x)})? {_DUAS_CASAS}",
        "numero", mu, f"x = {num(x)} {conta}.",
        fonte="Slides Conjuntos Nebulosos; Jang, seção 2.4",
        dados={"a": a, "b": b, "c": c, "d": d, "x": x, "mu": mu})


def q_gaussiana(rng: random.Random) -> Questao:
    sigma = _g(rng, [1, 2, 4])
    c = rng.randint(2, 8)
    dist = _g(rng, [0.5, 1, 1.5, 2]) * sigma / (2 if sigma == 4 else 1)
    x = c + _g(rng, [-1, 1]) * dist
    mu = float(gaussmf(x, [sigma, c]))
    expo = (x - c) ** 2 / (2 * sigma ** 2)
    return Questao(
        "Funções de pertinência",
        f"Seja A = gaussmf(x; σ = {sigma}, c = {c}). Quanto vale μ_A({num(x)})? {_DUAS_CASAS}",
        "numero", mu,
        f"μ_A(x) = exp(−(x − c)²/(2σ²)) = exp(−({num(x)} − {c})²/(2·{sigma}²)) = "
        f"exp(−{num(expo, 4)}) = {num(mu, 3)}.",
        fonte="Slides Conjuntos Nebulosos; Jang, seção 2.4",
        dados={"sigma": sigma, "c": c, "x": x, "expoente": expo, "mu": mu})


# --------------------------------------------------------------------------- operadores
_EXPLICA_T = {
    "min": lambda a, b, r: f"min({num(a)}, {num(b)}) = {num(r, 3)}",
    "produto": lambda a, b, r: f"{num(a)} · {num(b)} = {num(r, 3)}",
    "produto_limitado": lambda a, b, r: f"max(0, {num(a)} + {num(b)} − 1) = {num(r, 3)}",
    "produto_drastico": lambda a, b, r: (
        f"como {'μ_B = 1, o resultado é μ_A' if b == 1 else 'μ_A = 1, o resultado é μ_B' if a == 1 else 'nenhum dos graus é 1, o resultado é 0'}"
        f" = {num(r, 3)}"),
    "max": lambda a, b, r: f"max({num(a)}, {num(b)}) = {num(r, 3)}",
    "soma_probabilistica": lambda a, b, r: f"{num(a)} + {num(b)} − {num(a)}·{num(b)} = {num(r, 3)}",
    "soma_limitada": lambda a, b, r: f"min(1, {num(a)} + {num(b)}) = {num(r, 3)}",
    "soma_drastica": lambda a, b, r: (
        f"como {'μ_B = 0, o resultado é μ_A' if b == 0 else 'μ_A = 0, o resultado é μ_B' if a == 0 else 'nenhum dos graus é 0, o resultado é 1'}"
        f" = {num(r, 3)}"),
}


def _q_norma(rng: random.Random, t: bool) -> Questao:
    tabela = op.T_NORMAS if t else op.S_NORMAS
    nome = rng.choice(list(tabela))
    a, b = _g(rng, _GRAUS), _g(rng, _GRAUS)
    if nome == "produto_drastico" and rng.random() < 0.5:
        b = 1.0
    if nome == "soma_drastica" and rng.random() < 0.5:
        b = 0.0
    r = float(tabela[nome][1](a, b))
    tipo = "interseção (t-norma)" if t else "união (s-norma)"
    return Questao(
        "t-normas" if t else "s-normas",
        f"Com μ_A(x) = {num(a)} e μ_B(x) = {num(b)}, quanto vale a {tipo} "
        f"**{tabela[nome][0].lower()}**? {_DUAS_CASAS}",
        "numero", r, f"{tabela[nome][0]}: {_EXPLICA_T[nome](a, b, r)}.",
        fonte="Slides Conjuntos Nebulosos; Jang, seção 2.5",
        dados={"operador": nome, "a": a, "b": b, "resultado": r})


def q_tnorma(rng):
    return _q_norma(rng, True)


def q_snorma(rng):
    return _q_norma(rng, False)


def q_complemento(rng: random.Random) -> Questao:
    a = _g(rng, _GRAUS)
    if rng.random() < 0.5:
        lam = _g(rng, [-0.5, 1, 2, 3])
        r = float(op.complemento_sugeno(a, lam))
        enun = f"complemento de Sugeno com λ = {num(lam)}"
        conta = f"(1 − a)/(1 + λa) = (1 − {num(a)})/(1 + {num(lam)}·{num(a)}) = {num(r, 3)}"
        dados = {"a": a, "lambda": lam, "resultado": r}
    else:
        w = _g(rng, [2, 3])
        r = float(op.complemento_yager(a, w))
        enun = f"complemento de Yager com w = {w}"
        conta = f"(1 − a^w)^(1/w) = (1 − {num(a)}^{w})^(1/{w}) = {num(r, 3)}"
        dados = {"a": a, "w": w, "resultado": r}
    return Questao(
        "Complementos",
        f"Se μ_A(x) = {num(a)}, quanto vale o {enun}? {_DUAS_CASAS}",
        "numero", r, f"N(a) = {conta}. Com o complemento de Zadeh daria {num(1 - a)}.",
        fonte="Slides Conjuntos Nebulosos; Jang, seção 2.5", dados=dados)


def q_modificador(rng: random.Random) -> Questao:
    a = _g(rng, _GRAUS)
    nome = rng.choice(["muito", "extremamente", "mais_ou_menos", "intensificacao"])
    r = float(op.MODIFICADORES[nome][1](a))
    rotulo = {"muito": "muito A", "extremamente": "extremamente A", "mais_ou_menos": "mais ou menos A",
              "intensificacao": "INT(A) (intensificação de contraste)"}[nome]
    conta = {
        "muito": f"concentração: μ² = {num(a)}² = {num(r, 3)}",
        "extremamente": f"μ³ = {num(a)}³ = {num(r, 3)}",
        "mais_ou_menos": f"dilatação: √μ = √{num(a)} = {num(r, 3)}",
        "intensificacao": (f"como μ ≤ 0,5, INT = 2μ² = 2·{num(a)}² = {num(r, 3)}" if a <= 0.5 else
                           f"como μ > 0,5, INT = 1 − 2(1 − μ)² = 1 − 2·(1 − {num(a)})² = {num(r, 3)}"),
    }[nome]
    return Questao(
        "Modificadores",
        f"Se μ_A(x) = {num(a)}, quanto vale μ de **{rotulo}** em x? {_DUAS_CASAS}",
        "numero", r, conta[0].upper() + conta[1:] + ".",
        fonte="Slides Relação e Inferência Nebulosa; Jang, seção 3.3", dados={"modificador": nome, "a": a, "limiar": 0.5, "resultado": r})


def q_alfa_corte(rng: random.Random) -> Questao:
    a = rng.randint(0, 4)
    b = a + rng.randint(2, 4)
    c = b + rng.randint(2, 6)
    alfa = _g(rng, [0.2, 0.25, 0.4, 0.5, 0.6, 0.75, 0.8])
    inf, sup = a + alfa * (b - a), c - alfa * (c - b)
    qual = rng.choice(["inferior", "superior", "largura"])
    r = {"inferior": inf, "superior": sup, "largura": sup - inf}[qual]
    pergunta = {"inferior": "o limite inferior", "superior": "o limite superior",
                "largura": "a largura (limite superior menos inferior)"}[qual]
    return Questao(
        "α-cortes",
        f"O α-corte de A = trimf(x; {a}, {b}, {c}) para α = {num(alfa)} é um intervalo. "
        f"Quanto vale {pergunta} desse intervalo? {_DUAS_CASAS}",
        "numero", r,
        f"Na subida, μ = α em x = a + α(b − a) = {a} + {num(alfa)}·{b - a} = {num(inf, 3)}. Na descida, "
        f"x = c − α(c − b) = {c} − {num(alfa)}·{c - b} = {num(sup, 3)}. O α-corte é "
        f"[{num(inf, 3)}; {num(sup, 3)}]" + (f", de largura {num(sup - inf, 3)}." if qual == "largura" else "."),
        fonte="Slides Conjuntos Nebulosos; Jang, seção 2.2",
        dados={"a": a, "b": b, "c": c, "alfa": alfa, "b_menos_a": b - a, "c_menos_b": c - b, "inferior": inf, "superior": sup,
               "largura": sup - inf})


# --------------------------------------------------------------------------- relações
def q_composicao(rng: random.Random) -> Questao:
    R = np.array([[_g(rng, _GRAUS + [1.0]) for _ in range(3)] for _ in range(2)])
    S = np.array([[_g(rng, _GRAUS + [1.0]) for _ in range(2)] for _ in range(3)])
    tipo = rng.choice(["max-min", "max-produto"])
    M = composicao(R, S, tipo)
    i, k = rng.randrange(2), rng.randrange(2)
    r = float(M[i, k])
    t = "min" if tipo == "max-min" else "·"
    termos = [(f"min({num(R[i, j])}, {num(S[j, k])})" if t == "min" else f"{num(R[i, j])}·{num(S[j, k])}")
              for j in range(3)]
    valores = [min(R[i, j], S[j, k]) if t == "min" else R[i, j] * S[j, k] for j in range(3)]

    def mat(m):
        return "\n".join("| " + " | ".join(num(v) for v in linha) + " |" for linha in m)

    return Questao(
        "Relações e composição",
        f"Sejam as relações R (2×3) e S (3×2):\n\nR =\n\n| y1 | y2 | y3 |\n|---|---|---|\n{mat(R)}\n\n"
        f"S =\n\n| z1 | z2 |\n|---|---|\n{mat(S)}\n\n"
        f"Na composição **{tipo}** T = R ∘ S, quanto vale T(x{i + 1}, z{k + 1})? {_DUAS_CASAS}",
        "numero", r,
        f"T(x{i + 1}, z{k + 1}) = max(" + ", ".join(termos) + ") = max("
        + ", ".join(num(v, 3) for v in valores) + f") = {num(r, 3)}. Linha {i + 1} de R com a "
        f"coluna {k + 1} de S.",
        fonte="Slides Relação e Inferência Nebulosa; Jang, seção 3.2",
        dados={"tipo": tipo, "linha": i + 1, "coluna": k + 1, "R": R.tolist(), "S": S.tolist(), "termos": valores, "resultado": r})


# --------------------------------------------------------------------------- inferência
def q_disparo_gorjeta(rng: random.Random) -> Questao:
    from ..nucleo.exemplos import gorjeta
    sis = gorjeta()
    comida = _g(rng, [v / 2 for v in range(1, 20)])
    servico = _g(rng, [v / 2 for v in range(1, 20)])
    d = sis.inferir({"comida": comida, "serviço": servico}).para_dict()
    regra = rng.choice(d["regras"])
    graus = ", ".join(f"μ_{g['termo']}({g['variavel']}) = {num(g['grau'], 3)}" for g in regra["graus_antecedentes"])
    if len(regra["graus_antecedentes"]) > 1:
        comb = ("OU com o máximo: max(" + ", ".join(num(g["grau"], 3) for g in regra["graus_antecedentes"])
                + f") = {num(regra['grau_disparo'], 3)}")
    else:
        comb = "com um só antecedente, o grau de disparo é o próprio grau"
    return Questao(
        "Inferência Mamdani",
        f"No sistema da gorjeta (página Inferência passo a passo; E = mínimo, OU = máximo), a "
        f"comida recebeu nota {num(comida)} e o serviço nota {num(servico)}. Qual é o grau de disparo "
        f"da regra R{regra['regra']}: *{regra['texto']}*? {_DUAS_CASAS}",
        "numero", regra["grau_disparo"],
        f"Fuzzificação: {graus}. Combinando {comb}.",
        fonte="Slides Relação e Inferência Nebulosa; Jang, seção 4.2",
        dados={"regra": regra["regra"], "fuzzificacao": d["fuzzificacao"], "entradas": d["entradas"],
               "graus": [g["grau"] for g in regra["graus_antecedentes"]], "resultado": regra["grau_disparo"]})


def q_sugeno(rng: random.Random) -> Questao:
    w1, w2 = _g(rng, _GRAUS), _g(rng, _GRAUS)
    z1, z2 = rng.randint(0, 10), rng.randint(10, 30)
    r = (w1 * z1 + w2 * z2) / (w1 + w2)
    return Questao(
        "Inferência Sugeno",
        f"Num sistema Sugeno de ordem zero, a regra R1 disparou com grau w1 = {num(w1)} e tem "
        f"saída z1 = {z1}; a regra R2 disparou com w2 = {num(w2)} e tem saída z2 = {z2}. "
        f"Qual é a saída do sistema? {_DUAS_CASAS}",
        "numero", r,
        f"Média ponderada: (w1·z1 + w2·z2)/(w1 + w2) = ({num(w1)}·{z1} + {num(w2)}·{z2})/"
        f"({num(w1)} + {num(w2)}) = {num(w1 * z1 + w2 * z2, 3)}/{num(w1 + w2, 3)} = {num(r, 3)}.",
        fonte="Slides Relação e Inferência Nebulosa; Jang, seção 4.4",
        dados={"w1": w1, "w2": w2, "z1": z1, "z2": z2, "numerador": w1 * z1 + w2 * z2,
               "denominador": w1 + w2, "resultado": r})


def q_centroide(rng: random.Random) -> Questao:
    n = rng.choice([3, 4])
    xs = sorted(rng.sample(range(0, 11), n))
    mus = [_g(rng, _GRAUS + [1.0]) for _ in xs]
    r = float(centroide(np.array(xs, float), np.array(mus)))
    num_ = sum(x * m for x, m in zip(xs, mus))
    den = sum(mus)
    tabela = "| y | " + " | ".join(str(x) for x in xs) + " |\n|---|" + "---|" * n + "\n| μ(y) | " \
        + " | ".join(num(m) for m in mus) + " |"
    return Questao(
        "Defuzzificação",
        f"Um conjunto de saída discreto tem os graus abaixo:\n\n{tabela}\n\nQual é o centroide? {_DUAS_CASAS}",
        "numero", r,
        "Centroide = Σ y·μ(y) / Σ μ(y) = (" + " + ".join(f"{x}·{num(m)}" for x, m in zip(xs, mus))
        + f")/({' + '.join(num(m) for m in mus)}) = {num(num_, 3)}/{num(den, 3)} = {num(r, 3)}.",
        fonte="Slides Relação e Inferência Nebulosa; Jang, seção 4.2",
        dados={"y": xs, "mu": mus, "numerador": num_, "denominador": den, "resultado": r})


GERADORES = {
    "Funções de pertinência": [q_triangular, q_trapezoidal, q_gaussiana],
    "Operadores": [q_tnorma, q_snorma, q_complemento, q_modificador],
    "α-cortes": [q_alfa_corte],
    "Relações e composição": [q_composicao],
    "Inferência e defuzzificação": [q_disparo_gorjeta, q_sugeno, q_centroide],
}


def montar_quiz(temas: list[str], n: int = 6, semente: int | None = None,
                conceituais: bool = True) -> list[Questao]:
    """Sorteia n questões dos temas escolhidos, alternando numéricas e conceituais."""
    from .conceituais import CONCEITUAIS
    rng = random.Random(semente)
    geradores = [g for t in temas for g in GERADORES.get(t, [])]
    banco = [q for q in CONCEITUAIS if q.tema in temas or q.tema == "Geral"] if conceituais else []
    if not geradores and not banco:
        return []
    rng.shuffle(banco)
    questoes: list[Questao] = []
    while len(questoes) < n:
        usar_conceitual = banco and (not geradores or len(questoes) % 3 == 2)
        if usar_conceitual:
            questoes.append(banco.pop())
        elif geradores:
            questoes.append(rng.choice(geradores)(rng))
        else:
            break
    return questoes


def nota(acertos: int, total: int) -> str:
    if total == 0:
        return ""
    p = acertos / total
    if p == 1:
        return "Gabaritou!"
    if p >= 0.7:
        return "Muito bem."
    if p >= 0.4:
        return "No caminho certo. Veja as explicações das que errou."
    return "Vale revisar o conteúdo nos módulos do app e tentar de novo."

