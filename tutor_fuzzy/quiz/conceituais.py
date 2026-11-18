"""Questões conceituais de múltipla escolha, conferidas com os slides e o livro de Jang."""
from __future__ import annotations

from .questoes import Questao

_SLIDES_CONJ = "Slides Conjuntos Nebulosos; Jang, cap. 2"
_SLIDES_INF = "Slides Relação e Inferência Nebulosa; Jang, cap. 4"


def _c(tema, enunciado, opcoes, certa, explicacao, fonte):
    return Questao(tema, enunciado, "escolha", certa, explicacao, opcoes=opcoes, fonte=fonte)


CONCEITUAIS: list[Questao] = [
    _c("Funções de pertinência",
       "O que diferencia um conjunto nebuloso de um conjunto clássico?",
       ["Os elementos de um conjunto nebuloso são números reais.",
        "A pertinência pode assumir qualquer valor entre 0 e 1.",
        "Um conjunto nebuloso não pode ter elementos com pertinência 1.",
        "Um conjunto nebuloso sempre tem universo infinito."],
       1, "A função característica de um conjunto clássico só vale 0 ou 1. A função de pertinência "
          "generaliza essa ideia para o intervalo [0, 1], o que permite graus intermediários.",
       _SLIDES_CONJ),
    _c("Funções de pertinência",
       "Um conjunto nebuloso é dito **normal** quando:",
       ["sua altura é igual a 1;", "seu suporte é um intervalo;",
        "todos os α-cortes são vazios;", "a área sob a curva é 1."],
       0, "Altura é o maior grau de pertinência do conjunto. Se existe pelo menos um ponto com "
          "μ = 1 (núcleo não vazio), a altura é 1 e o conjunto é normal.", _SLIDES_CONJ),
    _c("α-cortes",
       "Se um conjunto nebuloso em ℝ é **convexo**, então todos os seus α-cortes são:",
       ["conjuntos unitários;", "intervalos;", "vazios;", "iguais ao suporte."],
       1, "Convexidade nebulosa equivale a todos os α-cortes serem conjuntos convexos, isto é, "
          "intervalos na reta. Note que isso não exige que a função de pertinência seja uma "
          "função convexa no sentido do cálculo.", "Slides Conjuntos Nebulosos; Jang, seção 2.2"),
    _c("α-cortes",
       "O **suporte** de um conjunto nebuloso A é o conjunto dos pontos em que:",
       ["μ_A(x) = 1", "μ_A(x) > 0", "μ_A(x) ≥ 0,5", "μ_A(x) = 0"],
       1, "Suporte: μ > 0. Núcleo: μ = 1. O suporte é o α-corte estrito com α = 0.",
       "Slides Conjuntos Nebulosos; Jang, seção 2.2"),
    _c("Operadores",
       "Qual axioma faz parte da definição de uma t-norma T?",
       ["T(a, 0) = a", "T(a, 1) = a", "T(a, a) = a para todo a", "T(a, b) ≥ max(a, b)"],
       1, "Os axiomas de t-norma são fronteira (T(0, 0) = 0 e T(a, 1) = a), monotonicidade, "
          "comutatividade e associatividade. O elemento neutro de uma t-norma é 1; o de uma "
          "s-norma é 0. A idempotência T(a, a) = a só vale para o mínimo.",
       "Slides Conjuntos Nebulosos; Jang, seção 2.5"),
    _c("Operadores",
       "Para quaisquer graus a e b, qual ordenação entre t-normas é sempre verdadeira?",
       ["min ≤ produto ≤ produto limitado ≤ produto drástico",
        "produto drástico ≤ produto limitado ≤ produto ≤ min",
        "produto ≤ min ≤ produto drástico ≤ produto limitado",
        "todas as t-normas dão o mesmo resultado"],
       1, "O produto drástico é a menor t-norma e o mínimo é a maior. Entre elas, "
          "max(0, a + b − 1) ≤ a·b ≤ min(a, b). Para s-normas a ordem se inverte: o máximo é a "
          "menor e a soma drástica é a maior. Você pode conferir no gráfico da página Conjuntos.",
       "Slides Conjuntos Nebulosos; Jang, seção 2.5"),
    _c("Operadores",
       "Pela lei de De Morgan com o complemento de Zadeh, qual s-norma é a dual do produto algébrico?",
       ["Máximo", "Soma limitada", "Soma probabilística", "Soma drástica"],
       2, "S(a, b) = 1 − T(1 − a, 1 − b) = 1 − (1 − a)(1 − b) = a + b − a·b, que é a soma "
          "probabilística. Os outros pares são mínimo e máximo, produto limitado e soma limitada, "
          "produto drástico e soma drástica.", "Slides Conjuntos Nebulosos; Jang, seção 2.5"),
    _c("Operadores",
       "Com os operadores de Zadeh, por que A ∩ Ā pode ser diferente do conjunto vazio?",
       ["Porque o complemento de Zadeh não é involutivo.",
        "Porque min(μ, 1 − μ) é positivo sempre que 0 < μ < 1.",
        "Porque o mínimo não é comutativo.",
        "Não pode: A ∩ Ā é sempre vazio."],
       1, "Para μ = 0,5, por exemplo, min(0,5; 0,5) = 0,5. As leis do terceiro excluído e da "
          "contradição deixam de valer nos conjuntos nebulosos, e isso é uma característica, não "
          "um defeito: um elemento pode ser em parte A e em parte não A.", _SLIDES_CONJ),
    _c("Operadores",
       "O modificador **muito** (concentração de Zadeh) aplicado a um conjunto A:",
       ["eleva μ_A ao quadrado, deixando o conjunto mais restrito;",
        "tira a raiz quadrada de μ_A, deixando o conjunto mais amplo;",
        "troca μ_A por 1 − μ_A;", "desloca o conjunto para a direita."],
       0, "muito A: μ²; como μ ≤ 1, os graus diminuem (exceto 0 e 1) e o conjunto fica mais "
          "restrito. mais ou menos A: √μ, a dilatação, que tem o efeito oposto.",
       "Slides Relação e Inferência Nebulosa; Jang, seção 3.3"),
    _c("Inferência e defuzzificação",
       "Num sistema Mamdani com implicação pelo **mínimo**, o que acontece com o conjunto "
       "consequente de uma regra que disparou com grau 0,4?",
       ["Ele é multiplicado por 0,4.", "Ele é cortado (truncado) na altura 0,4.",
        "Ele é ignorado, porque 0,4 < 0,5.", "Ele é deslocado em 0,4 unidades."],
       1, "Mínimo: μ(y) = min(0,4; μ_B(y)), um corte horizontal. Com a implicação produto "
          "(Larsen), o conjunto seria escalado: 0,4·μ_B(y). Os dois casos aparecem na página "
          "Inferência passo a passo.", _SLIDES_INF),
    _c("Inferência e defuzzificação",
       "Qual é a principal diferença entre os modelos de Mamdani e de Takagi-Sugeno?",
       ["Sugeno não usa funções de pertinência nos antecedentes.",
        "No Sugeno, o consequente de cada regra é uma função das entradas (por exemplo, uma "
        "constante ou um polinômio de primeiro grau).",
        "Mamdani só aceita uma entrada.",
        "Sugeno usa sempre a defuzzificação pelo centroide."],
       1, "Os antecedentes são iguais nos dois. No Sugeno, a saída de cada regra é um número "
          "z_i = f_i(x), e a saída do sistema é a média ponderada Σ w_i z_i / Σ w_i, sem a etapa de "
          "agregação de conjuntos e defuzzificação do Mamdani.",
       "Slides Relação e Inferência Nebulosa; Jang, seção 4.4"),
    _c("Inferência e defuzzificação",
       "Um sistema tem duas entradas, cada uma com 3 termos linguísticos. Quantas regras tem uma "
       "base de regras completa (uma regra para cada combinação de termos)?",
       ["3", "6", "9", "27"],
       2, "Cada combinação de um termo da primeira entrada com um termo da segunda gera uma regra: "
          "3 × 3 = 9. É o caso do controlador do tanque no Simulador de controle.", _SLIDES_INF),
    _c("Inferência e defuzzificação",
       "Quando o conjunto agregado tem um patamar no seu valor máximo, a defuzzificação pela "
       "**média dos máximos (MOM)** devolve:",
       ["o ponto mais à esquerda do patamar;", "o ponto médio do patamar;",
        "o centro de gravidade de todo o conjunto;", "o maior valor do universo de saída."],
       1, "MOM é a média dos pontos onde μ atinge o máximo. SOM e LOM são o menor e o maior desses "
          "pontos. Só o centroide e a bissetriz usam a forma inteira do conjunto.", _SLIDES_INF),
    _c("Inferência e defuzzificação",
       "No controlador nebuloso **incremental** do Simulador (u(k) = u(k−1) + ks·Δu), por que o "
       "erro em regime vai a zero numa referência constante?",
       ["Porque as funções de pertinência são triangulares.",
        "Porque a ação de controle acumula os incrementos, como a parte integral de um PI.",
        "Porque o defuzzificador é o centroide.", "Porque o processo não tem atraso."],
       1, "Enquanto houver erro, a regra correspondente gera um incremento diferente de zero e a "
          "ação continua mudando. Em equilíbrio a variação do erro é zero e, nessa coluna da "
          "tabela de regras, só o erro zero leva a 'manter' (Δu = 0). É o mesmo efeito da ação integral de um PI.",
       "EC3 (controle nebuloso incremental)"),
]
