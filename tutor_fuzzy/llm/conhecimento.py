"""Base de conhecimento curada e conferida contra os slides da disciplina e o
livro-texto (Jang, Sun e Mizutani, Neuro-Fuzzy and Soft Computing).

Ela tem dois usos:
* no modo offline, o tutor responde com o verbete mais próximo da pergunta;
* com um LLM, os verbetes relevantes vão junto no prompt como material de apoio,
  para a resposta se apoiar em conteúdo conferido (e não só na memória do modelo).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Verbete:
    titulo: str
    palavras: tuple[str, ...]
    texto: str
    fonte: str


BASE: list[Verbete] = [
    Verbete("Conjunto nebuloso", ("conjunto", "nebuloso", "fuzzy", "pertinencia", "zadeh", "definicao"),
            "Um conjunto nebuloso A num universo X é definido por uma função de pertinência "
            "μ_A: X → [0, 1]. Ela generaliza a função característica dos conjuntos clássicos, que só "
            "assume 0 ou 1: um elemento pode pertencer ao conjunto com um grau intermediário. A ideia "
            "foi proposta por Lotfi Zadeh em 1965 para modelar numericamente a imprecisão de termos "
            "como 'alto', 'morno' ou 'perto de'.",
            "Slides Conjuntos Nebulosos; Jang, cap. 2"),
    Verbete("Funções de pertinência mais usadas", ("triangular", "trapezoidal", "gaussiana", "sino",
                                                   "sigmoide", "sigmoidal", "trimf", "trapmf", "gaussmf",
                                                   "gbellmf", "sigmf", "funcao"),
            "Triangular trimf(x; a, b, c): sobe de a até o pico em b e desce até c. Trapezoidal "
            "trapmf(x; a, b, c, d): sobe de a a b, vale 1 entre b e c e desce até d. Gaussiana "
            "gaussmf(x; σ, c) = exp(−(x−c)²/(2σ²)). Sino generalizada gbellmf(x; a, b, c) = "
            "1/(1 + |(x−c)/a|^(2b)), que vale 0,5 em x = c ± a. Sigmoidal sigmf(x; a, c) = "
            "1/(1 + e^(−a(x−c))), que vale 0,5 em x = c e é aberta para um dos lados.",
            "Slides Conjuntos Nebulosos (exemplos do MATLAB); Jang, seção 2.4"),
    Verbete("Suporte, núcleo, altura e α-corte", ("suporte", "nucleo", "altura", "alfa", "corte",
                                                  "normal", "convexo", "convexidade", "singleton"),
            "Suporte: pontos com μ(x) > 0. Núcleo: pontos com μ(x) = 1. Altura: o maior grau do "
            "conjunto; se a altura é 1, o conjunto é normal. α-corte: A_α = {x | μ(x) ≥ α} (no "
            "α-corte estrito, μ(x) > α). Um conjunto é convexo quando μ(λx1 + (1−λ)x2) ≥ "
            "min(μ(x1), μ(x2)), o que equivale a todos os α-cortes serem intervalos. Singleton é o "
            "conjunto cujo suporte é um único ponto, com pertinência 1.",
            "Slides Conjuntos Nebulosos; Jang, seção 2.2"),
    Verbete("Operadores de Zadeh", ("uniao", "intersecao", "complemento", "zadeh", "minimo", "maximo",
                                    "operadores", "padrao"),
            "Os operadores padrão propostos por Zadeh são: interseção μ_{A∩B}(x) = min(μ_A(x), μ_B(x)), "
            "união μ_{A∪B}(x) = max(μ_A(x), μ_B(x)) e complemento μ_Ā(x) = 1 − μ_A(x). Eles não são os "
            "únicos possíveis: a interseção pode ser qualquer t-norma, a união qualquer s-norma e o "
            "complemento qualquer função que atenda aos axiomas de complemento.",
            "Slides Conjuntos Nebulosos; Jang, seção 2.3"),
    Verbete("t-normas (interseção)", ("t-norma", "tnorma", "norma", "intersecao", "produto", "limitado",
                                     "drastico", "axioma"),
            "Uma t-norma T: [0,1]×[0,1] → [0,1] atende a quatro axiomas: fronteira (T(0,0) = 0 e "
            "T(a,1) = a), monotonicidade, comutatividade e associatividade. Exemplos: mínimo min(a,b), "
            "produto algébrico a·b, produto limitado max(0, a+b−1) e produto drástico (a se b = 1, b se "
            "a = 1, 0 caso contrário). Para quaisquer a e b vale: drástico ≤ limitado ≤ produto ≤ "
            "mínimo.",
            "Slides Conjuntos Nebulosos; Jang, seção 2.5"),
    Verbete("s-normas (união)", ("s-norma", "snorma", "conorma", "uniao", "soma", "probabilistica",
                                "limitada", "drastica"),
            "Uma s-norma (t-conorma) S atende a fronteira (S(1,1) = 1 e S(a,0) = a), monotonicidade, "
            "comutatividade e associatividade. Exemplos: máximo max(a,b), soma probabilística a+b−a·b, "
            "soma limitada min(1, a+b) e soma drástica (a se b = 0, b se a = 0, 1 caso contrário). "
            "Vale: máximo ≤ soma probabilística ≤ soma limitada ≤ soma drástica.",
            "Slides Conjuntos Nebulosos; Jang, seção 2.5"),
    Verbete("Complementos nebulosos", ("complemento", "sugeno", "yager", "negacao", "nao"),
            "Um complemento N: [0,1] → [0,1] deve ter N(0) = 1 e N(1) = 0 e ser não crescente; "
            "opcionalmente, contínuo e involutivo (N(N(a)) = a). Exemplos: Zadeh N(a) = 1 − a; Sugeno "
            "N_λ(a) = (1−a)/(1+λa), com λ > −1; Yager N_w(a) = (1 − a^w)^(1/w), com w > 0. Com λ = 0 "
            "ou w = 1 ambos viram o complemento de Zadeh.",
            "Slides Conjuntos Nebulosos; Jang, seção 2.5"),
    Verbete("Leis de De Morgan e dualidade", ("morgan", "dual", "dualidade"),
            "Uma t-norma T e uma s-norma S são duais em relação a um complemento N quando "
            "N(T(a,b)) = S(N(a), N(b)). Com o complemento de Zadeh são duais: mínimo e máximo, produto "
            "e soma probabilística, produto limitado e soma limitada, produto drástico e soma drástica.",
            "Slides Conjuntos Nebulosos (exercício teórico); Jang, seção 2.5"),
    Verbete("Variável linguística e modificadores", ("variavel", "linguistica", "termo", "modificador",
                                                    "muito", "mais ou menos", "hedge", "concentracao",
                                                    "dilatacao"),
            "Uma variável linguística assume valores linguísticos (termos) como 'jovem', 'meia-idade' e "
            "'velho', cada um representado por um conjunto nebuloso no universo da variável. "
            "Modificadores alteram termos: 'muito A' é a concentração μ_A², 'mais ou menos A' é a "
            "dilatação μ_A^0,5 e 'não A' é o complemento.",
            "Slides Relação e Inferência Nebulosa; Jang, seção 3.3"),
    Verbete("Relação nebulosa e composição", ("relacao", "composicao", "max-min", "max-produto",
                                              "cartesiano", "matriz"),
            "Uma relação nebulosa binária R(X, Y) é um conjunto nebuloso no produto cartesiano X×Y, "
            "com grau μ_R(x, y) para cada par. A composição max-min de R(X,Y) e S(Y,Z) é "
            "μ_{R∘S}(x,z) = max_y min(μ_R(x,y), μ_S(y,z)); na max-produto troca-se o min pelo produto, "
            "e na max-estrela por uma t-norma qualquer.",
            "Slides Relação e Inferência Nebulosa; Jang, seção 3.2"),
    Verbete("Regras SE-ENTÃO e modus ponens generalizado", ("regra", "se", "entao", "modus", "ponens",
                                                            "antecedente", "consequente", "raciocinio",
                                                            "aproximado"),
            "Uma regra nebulosa 'SE x é A ENTÃO y é B' tem antecedente 'x é A' e consequente 'y é B', "
            "e é interpretada como uma relação nebulosa R(x, y). No modus ponens generalizado, dado o "
            "fato 'x é A′' (A′ parecido com A), conclui-se 'y é B′' com B′ = A′ ∘ R. Na interpretação "
            "de Mamdani (R = min(A, B)), B′ = min(w, B), em que w = max_x min(μ_A′(x), μ_A(x)) é o "
            "grau de compatibilidade entre o fato e o antecedente.",
            "Slides Relação e Inferência Nebulosa; Jang, seção 3.4"),
    Verbete("Sistema de inferência de Mamdani", ("mamdani", "inferencia", "fuzzificacao", "implicacao",
                                                 "agregacao", "linguistico", "passos"),
            "O modelo de Mamdani (modelo linguístico) tem regras com consequentes nebulosos. A "
            "inferência segue cinco passos: (1) fuzzificação das entradas; (2) cálculo do grau de "
            "disparo de cada regra, combinando os antecedentes com uma t-norma (E) ou s-norma (OU); "
            "(3) implicação, que corta o conjunto consequente na altura do grau de disparo (mínimo) ou "
            "o escala (produto, de Larsen); (4) agregação das saídas das regras, em geral pelo máximo; "
            "(5) defuzzificação do conjunto agregado.",
            "Slides Relação e Inferência Nebulosa; Jang, seção 4.2"),
    Verbete("Sistema de inferência de Sugeno (TSK)", ("sugeno", "takagi", "tsk", "funcional",
                                                     "media ponderada", "ordem", "linear"),
            "No modelo de Takagi-Sugeno-Kang as regras têm a forma 'SE x é A E y é B ENTÃO z = f(x, y)', "
            "com consequente funcional (em geral z = p·x + q·y + r). Na ordem zero, z é uma constante. A "
            "saída é a média dos z_i ponderada pelos graus de disparo w_i: z = Σ w_i z_i / Σ w_i. Não há "
            "defuzzificação por área, o que torna o modelo eficiente e adequado a ajuste por dados "
            "(ANFIS).",
            "Slides Relação e Inferência Nebulosa; Jang, seção 4.3"),
    Verbete("Modelo de Tsukamoto", ("tsukamoto", "monotonica", "monotono"),
            "No modelo de Tsukamoto o consequente de cada regra é um conjunto nebuloso com função de "
            "pertinência monotônica. A saída de cada regra é o valor z_i em que essa função atinge o "
            "grau de disparo w_i, e a saída do sistema é a média ponderada Σ w_i z_i / Σ w_i.",
            "Slides Relação e Inferência Nebulosa; Jang, seção 4.4"),
    Verbete("Defuzzificação", ("defuzzificacao", "centroide", "centro", "gravidade", "bissetriz", "mom",
                               "som", "lom", "maximos"),
            "Defuzzificar é escolher um número que represente o conjunto agregado. Centroide (centro de "
            "gravidade): z* = ∫ z μ(z) dz / ∫ μ(z) dz. Bissetriz: o ponto que divide a área em duas "
            "metades iguais. Média dos máximos (MOM): média dos pontos de pertinência máxima. Menor "
            "(SOM) e maior (LOM) dos máximos: o menor e o maior desses pontos. O centroide é o mais "
            "usado em controle por variar suavemente com as entradas.",
            "Slides Relação e Inferência Nebulosa; Jang, seção 4.2.1"),
    Verbete("Controle nebuloso", ("controle", "controlador", "pd", "pi", "incremental", "integral",
                                  "ganho", "escala", "malha", "planta", "processo"),
            "Um controlador nebuloso tem fuzzificação, base de regras, máquina de inferência e "
            "defuzzificação. As entradas costumam ser o erro e a variação do erro, normalizadas por "
            "ganhos de escala (ke, kd); a saída é desnormalizada por ks. Se a saída é a própria ação, "
            "o controlador é do tipo P (ou PD); se é a variação da ação, somada à ação anterior, é do "
            "tipo incremental (PI ou integral), que elimina o erro em regime. Os ganhos de escala "
            "afetam o desempenho tanto quanto as regras.",
            "Slides Sistemas Adaptativos e EC3; Jang, cap. 17"),
    Verbete("Sistemas adaptativos e ANFIS", ("anfis", "adaptativo", "neurofuzzy", "neuro", "treinamento",
                                             "hibrido", "gradiente", "minimos quadrados"),
            "O ANFIS representa um sistema de Sugeno como uma rede adaptativa de cinco camadas "
            "(pertinências, produto dos antecedentes, normalização, consequentes e soma). O "
            "aprendizado híbrido ajusta os parâmetros lineares dos consequentes por mínimos quadrados "
            "no passo direto e os parâmetros das pertinências por gradiente no passo reverso.",
            "Slides Sistemas Adaptativos; Jang, cap. 12"),
    Verbete("Aplicações reais", ("aplicacao", "aplicacoes", "metro", "sendai", "cimento", "maquina",
                                 "lavar", "camera", "industria", "exemplo real"),
            "Marcos históricos: Mamdani e Assilian (1975) controlaram uma máquina a vapor com regras "
            "nebulosas; nos anos 1980 o controle nebuloso foi usado em fornos de cimento na Dinamarca; "
            "em 1987 o metrô de Sendai, no Japão, passou a usar controle nebuloso na aceleração e "
            "frenagem. Depois vieram eletrodomésticos (máquinas de lavar, ar-condicionado), "
            "estabilização de câmeras, controle automotivo e sistemas de apoio à decisão.",
            "Jang, cap. 1 e 17; literatura de controle nebuloso"),
    Verbete("Nebuloso x probabilidade", ("probabilidade", "incerteza", "diferenca", "aleatorio"),
            "Grau de pertinência não é probabilidade. A probabilidade mede a chance de um evento bem "
            "definido ocorrer; a pertinência mede o quanto um elemento se encaixa num conceito vago. "
            "Uma água a 35 °C é morna com grau 0,8 sem nenhuma aleatoriedade envolvida. Além disso, os "
            "graus de pertinência de termos diferentes não precisam somar 1.",
            "Jang, cap. 2"),
    Verbete("Mamdani x Sugeno", ("comparacao", "diferenca", "vantagem", "escolher", "mamdani", "sugeno", "versus"),
            "Mamdani: regras mais interpretáveis (consequentes linguísticos), bom para conhecimento "
            "especialista, mas exige defuzzificação e é mais custoso. Sugeno: saída calculada por média "
            "ponderada, eficiente, contínua e adequada a otimização e ajuste por dados (ANFIS), mas "
            "com consequentes menos intuitivos.",
            "Jang, cap. 4"),
    Verbete("O app Tutor Fuzzy e suas páginas", ("site", "app", "aplicativo", "programa", "pagina", "paginas",
                                                 "modulo", "modulos", "funcionalidade", "funcionalidades",
                                                 "recurso", "recursos", "usar", "resumo", "menu"),
            "O Tutor Fuzzy tem nove páginas, contando o Início. Conjuntos nebulosos: desenha funções de pertinência e "
            "mostra α-cortes, t-normas, s-normas, complementos e modificadores. Inferência passo a "
            "passo: roda sistemas Mamdani e Sugeno e explica fuzzificação, disparo das regras, "
            "implicação, agregação e defuzzificação, com a superfície de controle. Simulador de "
            "controle: compara um controlador nebuloso com PI e liga-desliga no tanque de nível e no "
            "processo do EC3 e mostra as regras ativas em cada instante. Gerador de exemplos: a IA "
            "propõe um sistema nebuloso para um tema e o programa valida e executa. Quiz e "
            "aplicações: questões com valores sorteados e correção explicada, e aplicações reais "
            "com referência. Desafio do controlador: jogo em quatro fases em que o aluno monta as "
            "regras e os ganhos de um controlador nebuloso para uma caixa d'água e ganha estrelas "
            "pelo IAE e pelo sobressinal. Validação da IA: lista as respostas geradas pela IA na sessão para o "
            "aluno conferir com o livro e os slides, e mostra os checkpoints automáticos. "
            "Tutor: este chat. Em todas as páginas o programa faz as contas e a IA "
            "só explica os números calculados, que são conferidos por um verificador.",
            "Documentação do próprio app (README)"),
]


def _normaliza(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _tokens(s: str) -> set[str]:
    partes = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", _normaliza(s))
    out = set()
    for p in partes:
        out.add(p)
        out.update(p.split("-"))
    return {t for t in out if len(t) >= 2}


_IGNORAR = {"de", "da", "do", "das", "dos", "um", "uma", "que", "como", "qual", "quais", "e", "o", "a",
            "os", "as", "em", "no", "na", "para", "por", "com", "se", "eh", "sao", "entre", "fuzzy",
            "nebuloso", "nebulosa", "nebulosos", "logica", "sistema", "sistemas", "funciona"}


def buscar(pergunta: str, k: int = 3) -> list[Verbete]:
    """Busca simples por palavras-chave (sem dependências externas)."""
    q = _tokens(pergunta) - _IGNORAR
    pontos = []
    for v in BASE:
        chaves = set()
        for palavra in v.palavras:
            chaves |= _tokens(palavra)
        chaves |= _tokens(v.titulo)
        score = 0.0
        for t in q:
            if t in chaves:
                score += 1.0
            elif len(t) >= 5 and any(c.startswith(t[:5]) for c in chaves if len(c) >= 5):
                score += 0.5
        if score > 0:
            pontos.append((score, v))
    pontos.sort(key=lambda t: -t[0])
    if not pontos:
        return []
    # só acompanha o primeiro quem tem pelo menos metade da pontuação dele
    corte = pontos[0][0] / 2
    return [v for sc, v in pontos[:k] if sc >= corte]
