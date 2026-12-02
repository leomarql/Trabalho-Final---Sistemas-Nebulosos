---
title: "Tutor Fuzzy: sistemas nebulosos explicados com IA generativa"
subtitle: "Trabalho final de Sistemas Nebulosos, tema \"Professor de IA\""
author: "Leonardo Martins Marques Oliveira"
matricula: "2021014392"
instituicao: "Universidade Federal de Minas Gerais"
disciplina: "Sistemas Nebulosos"
professor: "Prof. Walmir Caminhas"
local: "Belo Horizonte"
date: "1º de dezembro de 2026"
lang: pt-BR
---

# Resumo {.unnumbered}

Este artigo apresenta o **Tutor Fuzzy**, um programa interativo em Python e Streamlit que usa
IA generativa para ensinar conjuntos nebulosos, sistemas de inferência, controle nebuloso e
aplicações práticas. A decisão central é separar as tarefas: o programa faz todas as contas
(pertinência, operadores, inferência Mamdani e Sugeno, defuzzificação e simulação) e o modelo de
linguagem só explica os números calculados, que um verificador automático confere. A precisão foi
validada por 257 testes automáticos, comparados com contas à mão, com os slides da disciplina, com o
Exercício Computacional 3 e com o scikit-fuzzy, e pela conferência humana de oito respostas da IA:
sete corretas e uma parcialmente correta. O app está publicado e inclui um jogo educativo com
narrativa.

**Palavras-chave:** lógica nebulosa; IA generativa; ensino; inferência de Mamdani; controle nebuloso.

# 1. Introdução

O trabalho final pede um recurso educacional que use IA generativa para explicar, de forma
acessível e interativa, conjuntos nebulosos, sistemas nebulosos, controle nebuloso e aplicações
práticas. Os critérios são precisão técnica (40%), inovação pedagógica (30%), qualidade técnica
(20%) e engajamento (10%).

O **Tutor Fuzzy** é um programa interativo em Python e Streamlit, o formato 2 do enunciado,
que é o formato de entrega escolhido. Dentro do programa, a IA generativa explica os cálculos,
responde dúvidas, gera exemplos e comenta erros. O programa também traz um jogo educativo, o
*Desafio do controlador*, como um dos seus módulos. Um vídeo de 7 min 30 s, narrado pelo autor, demonstra
o programa; ele não é um segundo formato, e sim o elemento humano ("narração real") que a etapa
de refinamento criativo pede.

A decisão de projeto que orienta todo o trabalho é: **o programa calcula e a IA explica.**
Modelos de linguagem escrevem bem, mas erram contas e inventam valores com confiança. Como a
precisão técnica é o critério de maior peso, toda conta (pertinência, operadores, inferência,
defuzzificação, simulação) é feita por código determinístico e testado. O modelo de linguagem
recebe o rastro desse cálculo e só o explica, e um verificador automático aponta qualquer número
citado no texto que o programa não tenha calculado.

**Onde encontrar**

| Item | Endereço |
|---|---|
| App publicado | <https://tutor-fuzzy-ufmg.streamlit.app/> |
| Vídeo de demonstração (7 min 30 s) | <https://youtu.be/RpNpgKihbyE> |
| Código-fonte | <https://github.com/leomarql/Trabalho-Final---Sistemas-Nebulosos> |

# 2. Visão geral do Tutor Fuzzy

O app tem nove páginas, todas com a configuração da IA na barra lateral (provedor e nível
*iniciante* ou *avançado*) e com um chat flutuante do tutor no canto da tela.

| Página | O que o aluno faz | Tema do enunciado |
|---|---|---|
| Conjuntos nebulosos | ajusta funções de pertinência (triangular, trapezoidal, gaussiana, sino, sigmoide), compara conjunto clássico e nebuloso, aplica t-normas, s-normas, complementos, modificadores e α-cortes | conjuntos nebulosos |
| Inferência passo a passo | escolhe um sistema (gorjeta, climatização, controlador do EC3, Sugeno didático), move as entradas e vê fuzzificação, disparo das regras, implicação, agregação e cinco métodos de defuzzificação, além da superfície de controle | sistemas nebulosos |
| Simulador de controle | compara um controlador nebuloso PD incremental com PI e liga-desliga num tanque de nível, ou repete o controlador do EC3; inspeciona as regras ativas em qualquer instante | controle nebuloso |
| Gerador de exemplos | pede à IA um sistema nebuloso sobre qualquer tema; o programa valida o JSON, devolve os erros ao modelo e executa o sistema aprovado | sistemas e aplicações |
| Quiz e aplicações | resolve questões com valores sorteados e correção explicada; lê seis aplicações reais com referência conferida | todos / aplicações |
| Desafio do controlador | jogo em 4 fases: transforma o saber de um operador em regras, vence o PI e enfrenta um vazamento | controle nebuloso |
| Tutor (chat) | conversa com o tutor, que usa uma base de conhecimento conferida | todos |
| Validação da IA | roda os checkpoints do cálculo e registra as respostas da IA para conferência com o livro e os slides | validação |

![Página Conjuntos nebulosos: função triangular com o ponto x = 4, o α-corte em 0,5 e a explicação do caso montado pelo aluno.](figuras/conjuntos.png)

# 3. Pesquisa direcionada: três conceitos-chave

O enunciado pede foco em 2 ou 3 conceitos. O app cobre os quatro temas, mas a profundidade (e os
checkpoints) se concentra em três, que formam uma cadeia: sem pertinência não há inferência, e
sem inferência não há controle.

## 3.1 Funções de pertinência e operações

Um conjunto nebuloso $A$ no universo $X$ é definido pela função de pertinência
$\mu_A : X \to [0, 1]$, que dá o grau com que cada elemento pertence a $A$. A triangular, por
exemplo, é

$$\mu_A(x) = \max\left(\min\left(\frac{x-a}{b-a}, \frac{c-x}{c-b}\right), 0\right).$$

As operações seguem os slides da disciplina e o livro-texto [1]: a interseção é uma t-norma
(mínimo, produto, produto limitado, drástico), a união é uma s-norma (máximo, soma
probabilística, soma limitada, drástica) e o complemento pode ser o padrão $1 - \mu$, o de
Sugeno ou o de Yager. O α-corte $A_\alpha = \{x : \mu_A(x) \ge \alpha\}$ liga o conjunto nebuloso
aos intervalos clássicos. A ordem dos parâmetros das funções é a do Fuzzy Logic Toolbox do
MATLAB, usada nas aulas.

## 3.2 Inferência Mamdani e Sugeno com defuzzificação

Num sistema **Mamdani** [3], cada regra *SE x é A E y é B ENTÃO z é C* tem um grau de disparo
$w = T(\mu_A(x_0), \mu_B(y_0))$. A implicação corta (mínimo) ou escala (produto) o consequente
$C$ por $w$; a agregação combina os consequentes pelo máximo; e a defuzzificação transforma o
conjunto agregado num número. O app calcula os cinco métodos (centroide, bissetriz, média,
menor e maior dos máximos); o centroide discreto é

$$z^* = \frac{\sum_i z_i\, \mu(z_i)}{\sum_i \mu(z_i)}.$$

No **Sugeno** (Takagi-Sugeno-Kang) [4], o consequente é uma função das entradas,
$z_i = p_i x + q_i y + r_i$, e a saída é a média ponderada $z = \sum w_i z_i / \sum w_i$, sem
defuzzificação. A página de inferência mostra os dois lado a lado com os mesmos antecedentes.

![Inferência passo a passo (gorjeta): implicação por mínimo, conjunto agregado e os cinco métodos de defuzzificação.](figuras/inferencia.png)

## 3.3 Controle nebuloso

O controlador do simulador e do jogo é um **PD nebuloso incremental**:

$$u(k) = u(k-1) + k_s \cdot \mathrm{FLC}\big(k_e\, e(k),\; k_d\, \Delta e(k)\big),$$

com erro $e = r - y$, variação $\Delta e(k) = e(k) - e(k-1)$ e uma tabela de 3 × 3 regras
(N, Z, P) com cinco ações de válvula. O incremento dá ação integral (erro nulo em regime), e o
$\Delta e$ antecipa a chegada ao ponto, como a ação derivativa. O processo não linear de
segunda ordem do EC3 (em regime, $y = 20(u - u^3)$) também está disponível, com os mesmos ganhos e
o mesmo IAE encontrados naquele exercício.

**Exemplos práticos coletados:** gorjeta, climatização (Mamdani e Sugeno), tanque de nível,
controlador do EC3 e seis aplicações reais com referência: Mamdani e Assilian (1975), forno de
cimento da FLSmidth, metrô de Sendai, Takagi e Sugeno (1985), ANFIS (1993) e produtos de
consumo [3–7].

# 4. Arquitetura: o programa calcula, a IA explica

![Simulador de controle: nebuloso PD x PI clássico no tanque de nível, com o instante t = 52 s marcado para inspeção das regras.](figuras/controle.png)

O código tem três camadas separadas:

1. **Núcleo de cálculo** (`tutor_fuzzy/nucleo`, `controle`): funções de pertinência,
   operadores, relações e composição max-min, Mamdani e Sugeno com **rastro completo** de cada
   passo, defuzzificação e simulação. Não depende de interface nem de IA. O núcleo é próprio
   (e não o scikit-fuzzy) para poder expor cada passo intermediário; o scikit-fuzzy é usado como
   implementação independente nos testes de precisão.
2. **Explicação** (`tutor_fuzzy/explicacao`, `llm`): textos offline gerados a partir do rastro,
   provedores de modelo de linguagem trocáveis (Gemini, padrão com chave gratuita; Claude;
   OpenAI; e um modo offline sem chave), prompts e uma base de conhecimento de 21 verbetes
   conferidos com os slides e o livro.
3. **Interface** (`paginas`, `tutor_fuzzy/ui`): Streamlit e Plotly.

**Fluxo de uma explicação.** O aluno monta um caso (por exemplo, comida 6 e serviço 6 na
gorjeta). O núcleo calcula e produz o rastro em JSON (graus de pertinência, grau de cada regra,
conjunto agregado, saída). O prompt envia ao modelo três blocos: as regras de precisão ("use só
os números do bloco `<calculo>`; não refaça contas"), o material conferido da base de
conhecimento e o rastro. A resposta volta em *streaming* e passa pelo **verificador de números**,
que extrai todo número citado e confere se ele aparece no rastro, na definição do sistema ou no
material. Se algum número não tiver respaldo, a tela avisa: "Números citados que o programa não
calculou: ... Confira antes de confiar neles."

**Robustez.** Sem chave, tudo funciona no modo offline. Com o Gemini, o app tenta modelos de
reserva se o padrão estiver indisponível, espera e repete em erros 429/503, limita o tempo de
cada chamada (30 s) e da pergunta inteira (75 s) e, se tudo falhar, responde pelo modo offline com
um aviso. A resposta do chat é gerada em segundo plano, então o aluno continua navegando.

# 5. Uso de IA generativa

**No desenvolvimento (prototipagem com IA).** O código foi escrito com o auxílio do Claude Code
(Anthropic), em ciclos curtos: o autor definia o comportamento, revisava o resultado no app e
pedia ajustes. Os testes automáticos foram escritos junto com cada módulo.

**Dentro do app (a IA como ferramenta explicativa).**

| Onde | O que a IA faz | Controle de precisão |
|---|---|---|
| Conjuntos nebulosos | explica a função de pertinência montada pelo aluno: grau no ponto, altura, suporte, núcleo e α-corte | recebe os valores calculados; verificador de números |
| Inferência passo a passo | explica o caso que o aluno montou, no nível escolhido | recebe o rastro; verificador de números |
| Simulador de controle | explica o instante escolhido (erro, regras ativas, ação) | idem |
| Tutor e chat flutuante | responde dúvidas livres, sabendo em que página o aluno está | base de conhecimento conferida; verificador |
| Gerador de exemplos | propõe um sistema nebuloso em JSON para qualquer tema | o programa valida o JSON e devolve os erros ao modelo, que corrige |
| Quiz | comenta o erro do aluno numa questão | recebe a questão e a resolução corretas |
| Desafio do controlador | dá uma dica a partir dos índices da tentativa | recebe os índices calculados |

![Chat flutuante do tutor aberto sobre a página de inferência (modo offline): a resposta vem da base de conhecimento, com a fonte.](figuras/chat.png)

# 6. Validação de conteúdo

## 6.1 Checkpoints críticos do cálculo

São **257 testes automáticos** (`pytest`), organizados em 29 grupos de checkpoints descritos em
`docs/checkpoints.md`. Eles comparam o cálculo com contas à mão, com o exercício de inferência
dos slides, com resultados analíticos, com o código e os resultados do EC3 e com o scikit-fuzzy
(diferença menor que $10^{-12}$ nas funções de pertinência e menor que 0,002 na
defuzzificação). A página **Validação da IA** roda oito desses checkpoints dentro do próprio app:

| Checkpoint | Fonte | Esperado | Calculado pelo app |
|---|---|---|---|
| trimf [3 4 5] em x = 3,5 e trapmf [2 3 7 9] em x = 8 | slides "Conjuntos Nebulosos" | 0,5 e 0,5 | 0,5 e 0,5 ✓ |
| Exercício de inferência com conjuntos discretos | slides "Relação e Inferência Nebulosa" | w = (0,5; 0,5); B′ = 0,5/y1 + 0,5/y2 | igual ✓ |
| Centroide de um triângulo (1, 2, 9) | geometria | 4 | 4 ✓ |
| Gorjeta (comida 6,5; serviço 9,8) | conta à mão | regras = (0; 0,04; 0,96) | igual ✓ |
| Climatização Mamdani (27 °C; 60 %) | conta à mão | regras = (0; 0; 0,2; 0,2; 0; 0,5) | igual ✓ |
| Sugeno de 1ª ordem com 2 regras (x = 5) | conta à mão (Jang, cap. 4) | y = 5,25 | 5,25 ✓ |
| Climatização Sugeno (27 °C; 60 %) | conta à mão | y = 50,2 / 0,7 = 71,71 | 71,7143 ✓ |
| Controlador nebuloso integral do EC3 | resultado do EC3 | IAE = 188,627 | 188,627 ✓ |

Também foram documentadas as diferenças conhecidas em relação ao MATLAB: menor e maior dos
máximos seguem a definição do livro (o MATLAB usa o valor absoluto), e o centroide usa a soma
discreta, como a função `defuzz`.

![Página Validação da IA: os oito checkpoints recalculados pelo app.](figuras/validacao.png)

## 6.2 Verificador de números

O verificador (`tutor_fuzzy/explicacao/verificacao.py`) é aplicado a todo texto que aparece no
app, gerado offline ou por modelo de linguagem. Os testes garantem que as explicações offline e
as resoluções do quiz (12 geradores de questões × 150 sementes) citam apenas números calculados,
e que o verificador detecta números inventados num caso construído ("0,97" e "21,3").

## 6.3 Comparação das explicações da IA com fontes acadêmicas

Cada resposta de um modelo de linguagem entra no registro da página Validação da IA, onde o
autor anota a fonte consultada (livro de Jang, Sun e Mizutani [1]; slides do prof. Walmir
Caminhas [2]), o veredito e a correção, e baixa tudo em CSV. A conferência foi feita no app
publicado em 1º de dezembro de 2026, nível *iniciante*, com oito pedidos que cobrem os três
conceitos-chave e os módulos que usam a IA. O modelo padrão (`gemini-3.8-flash`) não respondeu
naquele momento e todas as respostas vieram do modelo de reserva, **`gemini-3.6-flash`**, como o
próprio app avisou. Os registros completos estão em `docs/entrega/validacao_ia_rodada1.csv` e
`validacao_ia_rodada2.csv`.

| # | Origem | Pedido | Fonte consultada | Veredito | Observação |
|-|----|------|----|----|--------------------|
| 1 | Tutor (chat) | "O que é uma t-norma? Dê exemplos." | Jang, seção 2.5 | Correta | Axiomas, quatro t-normas e a ordem drástico ≤ limitado ≤ produto ≤ mínimo corretos. Os números de exemplo (0,7; 0,8; 0,56) foram criados pela IA e estão certos; o aviso do verificador é por isso |
| 2 | Tutor (chat) | "Qual a diferença entre α-corte e suporte?" | Jang, seção 2.2 | Parcialmente correta | Definições corretas, inclusive o suporte como α-corte estrito em α = 0; mas chama o grau de pertinência de "certeza", o que confunde pertinência com probabilidade |
| 3 | Inferência passo a passo | Explicar o resultado da gorjeta (comida 6, serviço 6) | Jang, seção 4.2 | Parcialmente correta → Correta | Na 1ª rodada (duas tentativas) o texto parou no meio; o trecho mostrado estava certo. Após a correção, a resposta completa traz os cinco passos na ordem certa e o centroide de 12,8844 % |
| 4 | Tutor (chat) | "Qual a diferença entre Mamdani e Sugeno?" | Jang, seções 4.2 e 4.3 | Correta | Consequente, defuzzificação x média ponderada e ligação com o ANFIS corretos; a fórmula de exemplo apareceu com código LaTeX sem formatar |
| 5 | Tutor (chat) | "Por que o centroide é o método de defuzzificação mais usado?" | Jang, seção 4.2.1 | Correta | Continuidade e uso de toda a área; cita os cinco valores calculados pelo app |
| 6 | Simulador de controle | Explicar o instante t = 52 s (tanque) | Slides de controle e EC3 | Parcialmente correta → Correta | Na 1ª rodada o texto parou no meio. Após a correção, regras 4 e 7 e sinais corretos; chama de "erro" o valor já multiplicado por $k_e$ (0,922) e diz que o nebuloso foi "mais preciso", um exagero, pois os dois zeram o erro em regime |
| 7 | Quiz | Comentar o erro (mínimo de 0,2 e 0,2; aluno respondeu 0,12) | Slides de Conjuntos Nebulosos | Correta | Resolução correta; o "erro mais provável" do aluno é um palpite da IA |
| 8 | Desafio do controlador | Dica na fase 1 com regras invertidas | física do tanque | Correta | Identificou que as regras estavam invertidas (nível baixo → fechar) e sugeriu a correção |

**Resumo.** Na versão final, **7 das 8 respostas foram corretas e 1 parcialmente correta;
nenhuma foi incorreta**. O único erro conceitual foi de linguagem: tratar grau de pertinência
como "certeza", justamente a confusão entre nebuloso e probabilidade que a disciplina
distingue. Em nenhuma explicação de cálculo (pedidos 3, 5, 6, 7 e 8) a IA citou um número que o
programa não tivesse calculado. O verificador apontou números em três respostas do chat (1, 2
e 4), mas todos eram exemplos criados pela própria IA para ilustrar a definição, e foram
conferidos à mão: nenhum estava errado.

**A validação encontrou um defeito do app.** Na primeira rodada, as explicações da Inferência e
do Simulador terminavam no meio de uma frase. A causa: o app limitava a resposta a 2.000 tokens,
e nos modelos Gemini 3.x esse limite inclui o raciocínio interno do modelo; como o pedido de
explicação leva o rastro completo do cálculo, sobrava pouco para o texto. A correção (limite de
8.192 tokens e um aviso na tela se o modelo ainda parar por limite) foi publicada no mesmo dia,
e os pedidos 3 e 6 foram refeitos numa segunda rodada, já completos.

As referências das seis aplicações reais foram conferidas no Crossref (DOI), na Scholarpedia e
em patentes; a lista com os links está em `docs/checkpoints.md`.

# 7. Refinamento humano e ciclos de retorno

**Elementos humanos.** A narração do vídeo é do autor, assim como a conferência das respostas da
IA (Seção 6.3) e a revisão final. Durante os testes, o autor pediu ajustes que mudaram o app:
campo de modelo em lista em vez de texto livre, tempo máximo de espera do Gemini, resposta do
chat em segundo plano e chat flutuante com botão de minimizar.

**Ciclos de retorno (feedback loops) no programa:**

- o Gerador devolve os erros de validação ao modelo, que corrige o sistema (até três tentativas);
- o Quiz corrige na hora, explica a resolução e pode pedir à IA um comentário sobre o erro;
- o jogo dá estrelas e uma dica a cada tentativa, calculadas pelos índices da simulação, e pode
  pedir uma dica à IA;
- a página Validação registra o veredito humano sobre cada resposta da IA.

**Um ciclo completo de validação e correção.** A conferência humana da Seção 6.3 mostrou
respostas cortadas na Inferência e no Simulador; a causa foi encontrada, corrigida com um teste
automático novo e publicada, e os mesmos pedidos foram refeitos com sucesso.

# 8. Resultados ilustrativos

**Simulador, tanque de nível, ganhos padrão** ($k_e = 2$, $k_d = 10$, $k_s = 0{,}4$; referência
1 → 2 → 1,5 → 2,5 m). Valores calculados pelo app:

| Controlador | IAE | Sobressinal máx. | Acomodação máx. | Variação total da válvula |
|---|---|---|---|---|
| Nebuloso PD incremental | 6,50 | 0,0 % | 10,0 s | 1,53 |
| PI clássico (Kp = 0,3; Ki = 0,05) | 6,92 | 7,2 % | 15,5 s | 1,29 |
| Liga-desliga (histerese 0,02 m) | 23,5 | 62,2 % | 50,0 s | 180,5 |

Com um vazamento aberto em t = 175 s, o nebuloso fica com IAE 6,73 e o PI com 8,50: as regras
continuam corrigindo enquanto houver erro, sem conhecer a perturbação. O controlador nebuloso
mexe um pouco mais na válvula que o PI, o preço de chegar mais rápido sem passar do ponto.

**Jogo.** Na fase 1, só com três regras escritas em palavras ("nível baixo, abro rápido; perto,
mantenho; alto, fecho rápido"), o aluno já controla a caixa d'água e ganha duas estrelas, mas vê
o nível passar da referência. A fase 2 introduz a variação do erro para frear antes do ponto (a
ideia da ação derivativa), a fase 3 pede ganhos que vençam o PI e a fase 4 abre um vazamento. As
metas de cada fase foram calibradas por simulação e são conferidas em `tests/test_jogo.py`.

![Desafio do controlador, fase 1: três regras escolhidas pelo aluno, duas estrelas e a resposta do nível.](figuras/jogo.png)

# 9. Atendimento aos critérios de avaliação

| Critério | Peso | Como o trabalho responde |
|---|---|---|
| Precisão técnica | 40% | o programa calcula e a IA só explica; 257 testes contra fontes (slides, livro, EC3, scikit-fuzzy); verificador de números em todo texto; validação humana registrada |
| Inovação pedagógica | 30% | explicação do caso que o próprio aluno montou, no nível escolhido; IA que gera exemplos validados pelo programa; quiz com valores sorteados; jogo em que o aluno escreve as regras |
| Qualidade técnica | 20% | app publicado e gratuito; funciona sem chave; provedores trocáveis com reserva e limite de tempo; testes automáticos |
| Engajamento | 10% | experimentação imediata com gráficos interativos; jogo com narrativa (a caixa d'água de Vila Nebulosa), fases e estrelas; chat em todas as páginas; vídeo narrado |

# 10. Limitações

- A qualidade do texto depende do modelo usado; o verificador confere os números, mas não os
  conceitos. Por isso a conferência humana da Seção 6.3 continua necessária.
- O verificador é conservador: num exemplo ilustrativo que a própria IA cria (como "0,7 e 0,8
  dão 0,56"), ele avisa mesmo quando a conta está certa, porque o número não veio do programa.
- No app publicado, o modelo padrão às vezes não responde e o app passa ao modelo de reserva;
  na validação, todas as respostas vieram do `gemini-3.6-flash`.
- No app publicado, os visitantes usam a chave gratuita do autor; se a cota diária acabar, o app
  passa ao modo offline, que responde só com a base de conhecimento.
- O registro de validação fica na sessão do navegador (recarregar a página apaga); por isso há o
  botão para baixar o CSV.
- O núcleo implementa os métodos vistos na disciplina, não todo o Fuzzy Logic Toolbox (por
  exemplo, sistemas do tipo 2 ficaram de fora).

# 11. Conclusão

O Tutor Fuzzy mostra uma forma de usar IA generativa no ensino de lógica nebulosa sem abrir mão
da precisão: o aluno experimenta, o programa calcula e mostra cada passo, e a IA traduz esse
cálculo em linguagem acessível, com os números conferidos. A combinação de visualização,
simulação, chat, quiz e jogo cobre os quatro temas do enunciado e cria pontes entre a teoria e
a aprendizagem visual, a experimentação, as aplicações reais e a narrativa.

# Referências {.nova-pagina}

1. J.-S. R. Jang, C.-T. Sun e E. Mizutani. *Neuro-Fuzzy and Soft Computing: A Computational
   Approach to Learning and Machine Intelligence*. Prentice Hall, 1997.
2. W. M. Caminhas. Notas de aula de Sistemas Nebulosos: "Conjuntos Nebulosos", "Relação e
   Inferência Nebulosa" e "Sistemas Adaptativos". UFMG, 2026.
3. E. H. Mamdani e S. Assilian. An experiment in linguistic synthesis with a fuzzy logic
   controller. *International Journal of Man-Machine Studies*, 7(1):1–13, 1975.
   doi:10.1016/S0020-7373(75)80002-2.
4. T. Takagi e M. Sugeno. Fuzzy identification of systems and its applications to modeling and
   control. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-15(1):116–132, 1985.
   doi:10.1109/TSMC.1985.6313399.
5. J.-S. R. Jang. ANFIS: adaptive-network-based fuzzy inference system. *IEEE Transactions on
   Systems, Man, and Cybernetics*, 23(3):665–685, 1993. doi:10.1109/21.256541.
6. L. P. Holmblad e J.-J. Østergaard. Control of a cement kiln by fuzzy logic. Em M. M. Gupta e
   E. Sanchez (orgs.), *Fuzzy Information and Decision Processes*, p. 389–399. North-Holland, 1982.
7. S. Yasunobu e S. Miyamoto. Automatic train operation system by predictive fuzzy control. Em
   M. Sugeno (org.), *Industrial Applications of Fuzzy Control*, p. 1–18. North-Holland, 1985.
8. L. A. Zadeh. Fuzzy sets. *Information and Control*, 8(3):338–353, 1965.
   doi:10.1016/S0019-9958(65)90241-X.
9. J. Warner et al. scikit-fuzzy: fuzzy logic toolkit for SciPy. <https://github.com/scikit-fuzzy/scikit-fuzzy>.

# Apêndice A. Como executar {.nova-pagina}

O app está publicado em <https://tutor-fuzzy-ufmg.streamlit.app/> e não precisa de instalação. Para rodar localmente:

```bash
git clone https://github.com/leomarql/Trabalho-Final---Sistemas-Nebulosos
cd Trabalho-Final---Sistemas-Nebulosos
pip install -r requirements.txt
streamlit run app.py          # o app abre em http://localhost:8501
pip install -r requirements-dev.txt && pytest   # 257 testes
```

Para usar o Gemini, crie uma chave gratuita no Google AI Studio e cole-a na barra lateral, ou
crie `.streamlit/secrets.toml` com `GEMINI_API_KEY = "..."` (ver `docs/configurar_ia.md`).

# Apêndice B. Declaração de uso de IA

O tema do trabalho exige IA generativa. O código do app foi desenvolvido com o auxílio do Claude
Code (Anthropic), e este relatório e o roteiro do vídeo partiram de rascunhos gerados pela mesma
ferramenta, revisados e completados pelo autor. As respostas mostradas no app vêm do Gemini (Google) ou do modo offline.
A escolha do tema e dos conceitos, a validação do conteúdo, a narração do vídeo e a revisão final
são do autor.
