# Publicar o Tutor Fuzzy no Streamlit Community Cloud

Tempo: uns 10 minutos, mais 3 a 5 minutos de instalação automática. É gratuito. Você só precisa
da conta do GitHub (`leomarql`) e da chave do Gemini criada no Google AI Studio
(ver [configurar_ia.md](configurar_ia.md), seção 1).

O repositório já está pronto para isso: `requirements.txt` com versões fixas e testadas,
`.streamlit/config.toml` com o tema, e o app lê a chave de `st.secrets["GEMINI_API_KEY"]`.
**A chave nunca vai para o código nem para o GitHub**: ela fica só nos Secrets do Streamlit.

## Passo a passo

1. **Entrar.** Abra <https://share.streamlit.io> e clique em **Continue with GitHub**. Autorize
   o Streamlit a ver os seus repositórios. O repositório é **privado**, então aceite também o
   acesso a repositórios privados quando o GitHub perguntar.
2. **Criar o app.** Clique em **Create app** (canto superior direito) e escolha a opção de
   publicar a partir do GitHub (**Deploy a public app from GitHub**).
3. **Preencher:**
   - Repository: `leomarql/Trabalho-Final---Sistemas-Nebulosos`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL (opcional): por exemplo `tutor-fuzzy-ufmg` (o endereço fica
     `https://tutor-fuzzy-ufmg.streamlit.app`; se o nome estiver ocupado, escolha outro).
4. **Advanced settings** (antes de publicar):
   - Python version: **3.13** (foi a versão testada; 3.12 também serve).
   - Secrets: cole exatamente a linha abaixo, trocando o texto pela sua chave (que começa com
     `AIza`), entre aspas:

     ```toml
     GEMINI_API_KEY = "cole-sua-chave-aqui"
     ```

   Clique em **Save**.
5. **Deploy.** Clique em **Deploy** e espere a instalação (aparece um log à direita). Quando
   terminar, o app abre sozinho.
6. **Deixar o link aberto para o professor.** Como o repositório é privado, o Streamlit pode
   publicar o app como privado. No app aberto, clique em **Share** (canto superior direito) e
   marque que o app é público (**This app is public and searchable**). Teste o link numa
   janela anônima do navegador: tem que abrir sem pedir login.
   - Se a opção de app público não aparecer, há duas saídas: convidar o e-mail do professor
     em **Share**, ou tornar o repositório público no GitHub (Settings → General → Danger
     Zone → Change visibility). A segunda também deixa o professor ver o código.

## Conferir se a IA está ligada

No app publicado, a barra lateral deve mostrar **Provedor: Gemini (Google)** já escolhido e o
campo da chave vazio com a frase "usando a chave do ambiente". Faça uma pergunta no
**Tutor (chat)**: a resposta deve vir do modelo (aparece "Consultando o gemini-...") e sem o
aviso de modo offline.

Se aparecer **Offline**, a chave não foi lida: em <https://share.streamlit.io>, nos três
pontinhos do app → **Settings** → **Secrets**, confira se o nome é exatamente
`GEMINI_API_KEY` e se a chave está entre aspas. Salvar reinicia o app.

## Depois de publicar

- Ponha o link no README (seção "App publicado"), no relatório e na descrição do vídeo.
- Quem acessa o link usa a sua chave, dentro do limite gratuito do Google. Se o limite
  acabar, o app avisa e responde pelo modo offline; nada é cobrado enquanto você não ativar
  faturamento no Google Cloud.
- Toda mudança na branch `main` é publicada sozinha em 1 ou 2 minutos.
- Apps gratuitos "dormem" depois de alguns dias sem acesso. Quem abrir o link vê um botão
  para acordar o app (leva menos de um minuto). Abra o link você mesmo pouco antes da
  avaliação.
- Se a chave vazar, apague-a no AI Studio, crie outra e troque em **Settings → Secrets**.
