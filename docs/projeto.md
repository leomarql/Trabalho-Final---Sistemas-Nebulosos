# Como o Tutor Fuzzy atende ao enunciado

Enunciado: "Professor de IA: Sistemas Fuzzy Explicados por Inteligência Artificial
Generativa" (prof. Walmir Caminhas). Formato escolhido: **programa computacional interativo**
(formato 2), com um **jogo** como módulo do programa (página Desafio do controlador). Um
**vídeo** narrado pelo autor demonstra o programa: é a "narração real" da etapa de refinamento
criativo, não um segundo formato.

## Os quatro temas do objetivo

| Tema | Onde está no app |
|---|---|
| Conjuntos nebulosos | página Conjuntos nebulosos: funções de pertinência, clássico x nebuloso, α-cortes, t-normas, s-normas, complementos, modificadores |
| Sistemas nebulosos | página Inferência passo a passo: Mamdani e Sugeno, cada passo explicado, superfície de controle; Gerador de exemplos |
| Controle nebuloso | página Simulador de controle: tanque de nível e processo do EC3, nebuloso x PI x liga-desliga, regras ativas em cada instante, explicação pela IA; jogo Desafio do controlador |
| Aplicações práticas | página Quiz e aplicações (aba Aplicações reais, com referências conferidas); Gerador de exemplos para qualquer tema |

## Funcionalidades pedidas no formato 2

| Pedido no enunciado | Implementação |
|---|---|
| Python + scikit-fuzzy + Gradio/Streamlit | Python e Streamlit. O cálculo tem núcleo próprio, para mostrar cada passo; o scikit-fuzzy é a implementação independente usada nos testes de precisão |
| Integração com API de LLM (OpenAI/Gemini) | Gemini (padrão, com chave gratuita), OpenAI e Claude, trocáveis na barra lateral; modo offline sem chave |
| Chatbot que responde dúvidas | página Tutor e chat flutuante em todas as páginas, com base de conhecimento conferida e nível iniciante ou avançado |
| Visualizador interativo de funções de pertinência | página Conjuntos nebulosos, com explicação da função montada (offline e pela IA) |
| Simulador de controle com explicações em tempo real | página Simulador: explicação de cada instante escolhido (offline) e botão "Explicar este instante" com o modelo de linguagem |
| Gerador automático de exemplos | página Gerador de exemplos: a IA propõe o sistema em JSON, o programa valida, devolve os erros ao modelo e executa |

## Etapas do projeto

**1. Pesquisa direcionada (2 a 3 conceitos-chave).** O foco, com mais profundidade e
checkpoints, ficou em três conceitos:

1. **Funções de pertinência e operações** (t-normas, s-normas, α-cortes), a base de tudo.
2. **Inferência Mamdani e Sugeno com defuzzificação**, o mecanismo de um sistema nebuloso.
3. **Controle nebuloso**, a aplicação central da disciplina, ligada ao EC3.

Exemplos práticos coletados: gorjeta, climatização (Mamdani e Sugeno), tanque de nível,
controlador do EC3 e seis aplicações reais com referência (Mamdani e Assilian, forno de
cimento, metrô de Sendai, Takagi-Sugeno, ANFIS, produtos de consumo).

**2. Prototipagem com IA.** O código foi escrito com o Claude Code. Dentro do app, a IA
generativa escreve as explicações dos cálculos, responde no chat, propõe sistemas no Gerador
e comenta os erros do Quiz.

**3. Validação de conteúdo.**

- **Checkpoints críticos.** Mais de 250 testes automáticos (257 em 01/12) comparam o cálculo com contas à
  mão, o exercício dos slides, resultados analíticos, o EC3 e o scikit-fuzzy
  ([checkpoints.md](checkpoints.md)). A página **Validação da IA** roda os principais na
  hora.
- **Números conferidos.** Um verificador aponta qualquer número citado pela IA que o
  programa não calculou. Isso vale para o chat, as explicações e o Quiz.
- **Comparação com fontes acadêmicas.** Toda resposta de um modelo de linguagem entra no
  registro da página Validação da IA. Lá o autor anota a fonte consultada (livro de Jang,
  slides) e o veredito, e baixa o registro em CSV para o relatório. As referências das
  aplicações reais foram conferidas no Crossref, na Scholarpedia e nas patentes.

**4. Refinamento humano.**

- **Narração real** no vídeo, feita pelo autor.
- **Ciclos de retorno no programa:**
  - o Gerador devolve os erros de validação ao modelo, que corrige o sistema;
  - o Quiz corrige na hora, explica e pode pedir à IA um comentário sobre o erro;
  - a página Validação registra o veredito humano;
  - o jogo dá estrelas e uma dica a cada tentativa, calculadas pelos índices da simulação, e pode pedir uma dica à IA.
- **Ajustes pedidos pelo autor durante os testes:**
  - lista de modelos em vez de campo livre;
  - tempo máximo de espera do Gemini;
  - resposta do chat em segundo plano;
  - chat flutuante com botão de minimizar.

## Exemplos concretos do enunciado

| Conceito | Sugestão do enunciado | No app |
|---|---|---|
| Funções de pertinência | imagens "morna" x temperatura precisa | Conjuntos nebulosos: comparação clássico x nebuloso |
| Sistema de inferência | código com comentários didáticos | Gerador: o sistema da IA vira JSON validado e executado; cada passo explicado na Inferência |
| Defuzzificação | visualizações matemáticas interativas | Inferência: agregado, cinco métodos e superfície de controle |
| Casos reais | estudos de caso | Aplicações reais com referências e Gerador para qualquer tema |

## Critérios de avaliação

| Critério | Peso | Como o app responde |
|---|---|---|
| Precisão técnica | 40% | o programa calcula e a IA só explica; testes contra fontes; verificador de números; validação humana registrada |
| Inovação pedagógica | 30% | explicação do caso que o aluno montou, no nível escolhido; gerador que valida a IA; quiz com valores sorteados; jogo |
| Qualidade técnica | 20% | app publicado, modo offline, provedores trocáveis, testes automáticos |
| Engajamento | 10% | experimentação imediata; jogo com narrativa (a caixa d'água de Vila Nebulosa), fases e estrelas; vídeo narrado |

## O que ainda falta

| Item | Responsável | Data prevista |
|---|---|---|
| ~~Publicação no Streamlit Cloud~~: feita, <https://tutor-fuzzy-ufmg.streamlit.app/> | autor | 01/12 |
| ~~Validação humana das respostas da IA~~: feita, 8 pedidos (relatório, Seção 6.3) | autor | 01/12 |
| Vídeo narrado ([roteiro](entrega/roteiro_video.md)) | autor | 01/12 |
| Relatório ([rascunho](entrega/relatorio.md)): nome e matrícula, link do vídeo e apagar o aviso do início | autor | 01/12 |
