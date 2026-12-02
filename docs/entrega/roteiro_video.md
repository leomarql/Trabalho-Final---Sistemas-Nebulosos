# Roteiro do vídeo de demonstração (planejado para cerca de 4 min 30 s)

> **Vídeo gravado:** <https://youtu.be/RpNpgKihbyE> (7 min 28 s).

Formato: gravação da tela do app publicado, com a sua voz. O vídeo demonstra o programa, que é
o formato de entrega escolhido (formato 2); a sua voz é a "narração real" que a etapa de
refinamento criativo do enunciado pede. O roteiro mirava os 3 a 5 minutos que o enunciado sugere
para o formato de vídeo; como aqui o vídeo é a demonstração do programa, a versão gravada ficou com
7 min 28 s. As falas abaixo são sugestões: leia em voz alta
uma vez e ajuste para o seu jeito de falar. Não precisa decorar; pausas e pequenos tropeços são
normais.

## Antes de gravar (10 min)

1. Abra o **app publicado**, <https://tutor-fuzzy-ufmg.streamlit.app/> (não o local), numa janela do navegador em tela cheia, com zoom de
   110% a 125% (Ctrl + `+`) para o texto ficar legível no vídeo.
2. Confira na barra lateral: **Provedor: Gemini (Google)**, nível **iniciante**. Em **Modelo**,
   escolha **gemini-3.6-flash**: nos testes de 1º/12 o `gemini-3.8-flash` respondeu "sobrecarregado"
   em todas as tentativas, e cada troca automática de modelo soma de 10 a 30 s de espera. Mesmo
   assim, uma explicação da IA leva de 30 a 40 s para aparecer: continue gravando e corte a espera
   na edição.
3. Faça um "aquecimento" que não entra no vídeo: uma pergunta no Tutor, para o app acordar e a
   primeira resposta do Gemini não demorar durante a gravação.
4. Recarregue a página (F5) para começar a gravação com o chat vazio.
5. Gravador no Windows: **Xbox Game Bar** (Win + Alt + R inicia e para) ou **OBS Studio**. Use um
   fone com microfone, num lugar silencioso. Edição simples (cortar começo e fim, juntar
   trechos): **Clipchamp**, que já vem no Windows.
6. Dica: grave cena por cena (são 7). Se errar, regrave só aquela cena e junte no Clipchamp.

## Cenas

| # | Tempo | Tela e ações | Fala |
|---|---|---|---|
| 1 | 0:00–0:25 | **Início.** Mostre a página inteira, devagar; passe o mouse pelos módulos. | "Olá, eu sou o Leonardo, e este é o Tutor Fuzzy, meu trabalho final de Sistemas Nebulosos. A pergunta do trabalho era: como usar IA generativa para ensinar lógica nebulosa sem que ela ensine errado? A minha resposta foi separar as tarefas: o programa faz todas as contas, e a IA só explica os números que o programa calculou." |
| 2 | 0:25–1:05 | **Conjuntos nebulosos.** Na aba Funções de pertinência, arraste o **Ponto x** de 2 até 4 e mexa no **α**. Depois abra a aba **Clássico x nebuloso** por alguns segundos. | "Começando pela base: um conjunto nebuloso dá a cada valor um grau de pertinência entre zero e um. Aqui, com a triangular de 2 a 8, o ponto 4 pertence com grau 0,67. Ao mexer no alfa, o app mostra o alfa-corte, o intervalo dos valores com grau pelo menos alfa. E nesta aba dá para comparar com o conjunto clássico, em que a fronteira é abrupta: ou pertence, ou não." |
| 3 | 1:05–2:00 | **Inferência passo a passo**, sistema **Gorjeta**. Mova comida e serviço. Role pela fuzzificação, regras, implicação e agregação até a defuzzificação. Clique em **Explicar este resultado com Gemini (Google)** e espere o texto aparecer. Aponte com o mouse a linha verde "Todos os números citados foram conferidos". | "Aqui está o coração do sistema nebuloso, o Mamdani, passo a passo: fuzzificação das entradas, grau de disparo de cada regra, implicação pelo mínimo, agregação pelo máximo e, no fim, a defuzzificação, com cinco métodos lado a lado. Agora eu peço para a IA, o Gemini, explicar este caso. Ela recebe o rastro do cálculo, não faz conta nenhuma, e um verificador confere cada número que ela cita. Se a IA inventasse um valor, aparecia um aviso aqui." |
| 4 | 2:00–2:45 | **Simulador de controle**, Tanque de nível. Mostre o gráfico nebuloso x PI. Arraste o **instante** para perto de t = 52 s e mostre as regras ativas. Ligue **Abrir um vazamento** e mostre o gráfico mudar. | "No controle nebuloso, comparo um controlador PD nebuloso com um PI clássico num tanque de nível. O nebuloso chega à referência sem passar do ponto, e o PI passa uns 7%. Escolhendo um instante, o app mostra quais regras estão agindo e por quê. E se eu abrir um vazamento, o controlador corrige sozinho, porque as regras continuam agindo enquanto houver erro." |
| 5 | 2:45–3:30 | **Desafio do controlador**, fase 1. Escolha **abrir rápido / manter / fechar rápido** e clique em **Testar meu controlador**. Mostre as estrelas e o gráfico. Role até a dica. | "Para engajar, transformei o controle num jogo. A caixa d'água de Vila Nebulosa perdeu o seu operador, e o aluno precisa transformar o caderno dele em regras: nível baixo, abro rápido; perto, mantenho; alto, fecho rápido. Com só três regras em palavras, o controlador já funciona e ganha duas estrelas, mas o nível passa do ponto. A dica explica o que falta, e nas próximas fases o aluno usa a variação do erro, enfrenta o PI e um vazamento." |
| 6 | 3:30–4:05 | Abra o **chat flutuante** (botão Tutor) e pergunte: *"Qual a diferença entre Mamdani e Sugeno?"*. Enquanto responde, mostre que dá para continuar usando a página. Depois vá à **Validação da IA**: mostre os 8 checkpoints e um item do registro com o seu veredito. | "O tutor está em todas as páginas e responde dúvidas com uma base de conhecimento conferida nos slides e no livro do Jang. E para a validação: esta página recalcula oito casos com resposta conhecida, como o exercício de inferência dos slides e o resultado do EC3, e guarda cada resposta da IA para eu conferir com as fontes e anotar o veredito. Foi assim que fiz a validação do relatório." |
| 7 | 4:05–4:30 | Volte ao **Início** ou mostre rapidamente o **Quiz** com uma questão corrigida. | "Além disso, o app tem um quiz com valores sorteados e um gerador de exemplos, em que a IA propõe um sistema para qualquer tema e o programa valida antes de executar. Ao todo são mais de 250 testes automáticos garantindo que as contas batem com as fontes. O link do app e o código estão na descrição. Obrigado!" |

## Depois de gravar

1. Corte o começo e o fim no Clipchamp e exporte em 1080p.
2. Publique no YouTube como **Não listado** (ou no Google Drive com "qualquer pessoa com o link
   pode ver") e copie o link.
3. Na descrição do vídeo, cole o texto da seção "Descrição do vídeo", logo abaixo.
4. Cole o link do vídeo no README (seção "App publicado") e no relatório (Seção 1).

## Descrição do vídeo (copiar e colar)

```text
Tutor Fuzzy: sistemas nebulosos explicados com IA generativa
Trabalho final de Sistemas Nebulosos (UFMG), tema "Professor de IA".

O programa faz todas as contas (pertinência, inferência Mamdani e Sugeno, defuzzificação e
simulação de controle) e a IA generativa (Gemini) só explica os números calculados, que são
conferidos por um verificador automático.

App: https://tutor-fuzzy-ufmg.streamlit.app/
Código: https://github.com/leomarql/Trabalho-Final---Sistemas-Nebulosos

0:00 Apresentação
0:25 Conjuntos nebulosos
1:05 Inferência passo a passo e explicação pela IA
2:00 Simulador de controle
2:45 Jogo: Desafio do controlador
3:30 Tutor (chat) e Validação da IA
4:05 Quiz, gerador de exemplos e encerramento
```

Se o tempo das cenas mudar na gravação, ajuste os minutos da lista (o YouTube transforma essas
linhas em capítulos clicáveis; a primeira precisa ser 0:00).

## Se algo der errado durante a gravação

- **A IA demorou ou deu erro:** o app responde pelo modo offline com um aviso. Pare, espere um
  minuto e regrave só aquela cena. O aquecimento antes de gravar evita a maior parte disso.
- **Passou de 5 minutos:** corte a cena 7, que é a menos importante.
- **O app "dormiu"** (tela pedindo para acordar): clique no botão, espere carregar e recomece.
