# Avisos de Concursos por E-mail

Todo dia, por volta das 7h, um robô no GitHub procura concursos e manda para o seu e-mail.
Nada precisa ser instalado no seu PC.

## Testar no seu PC (opcional, precisa do Python)
1. Dê dois cliques em **configurar.bat** e responda escolhendo os números das listas (pode marcar várias áreas).
2. Dê dois cliques em **testar.bat**. Ele busca os concursos e abre a prévia. **Nenhum e-mail é enviado.**

## Mandar um e-mail de teste pelo PC (opcional)
1. Dê dois cliques em **configurar_email.bat**. O Bloco de Notas abre.
2. Preencha depois de cada `=`, salve (Ctrl+S) e feche.
3. Dê dois cliques em **enviar_teste.bat**.

A senha fica em `segredo_concursos.txt`, na sua pasta de usuário, **fora** deste projeto.
Nunca copie esse arquivo para a pasta do projeto.

## Passo 1: conta no GitHub
Crie uma conta grátis em https://github.com

## Passo 2: criar o repositório (a "pasta" na nuvem)
1. Clique em **+** (canto de cima) e em **New repository**.
2. Nome: `avisos-concursos`.
3. Marque **Private** (seu perfil tem idade e cidade).
4. Marque **Add a README file** e clique em **Create repository**.

## Passo 3: enviar os arquivos
1. No repositório, clique em **Add file > Upload files**.
2. Abra a pasta do projeto no Windows, selecione tudo (inclusive a pasta `.github`) e arraste para a página.
3. Clique em **Commit changes**.
4. Confira se apareceu a pasta `.github/workflows` com 2 arquivos.
   Se não apareceu: **Add file > Create new file**, digite o nome `.github/workflows/diario.yml`,
   cole o conteúdo do arquivo (abra com o Bloco de Notas) e salve. Repita para `configurar.yml`.

## Passo 4: senha de app do Gmail
1. Em https://myaccount.google.com/security ative a **Verificação em duas etapas**.
2. Acesse https://myaccount.google.com/apppasswords
3. Crie uma senha com o nome "Concursos" e copie as 16 letras.

**Nunca** escreva essa senha dentro dos arquivos nem envie para ninguém.

## Passo 5: guardar os segredos
No repositório: **Settings > Secrets and variables > Actions > New repository secret**.

| Nome | Valor |
|---|---|
| `EMAIL_REMETENTE` | seu Gmail |
| `SENHA_APP` | as 16 letras |
| `EMAIL_DESTINO` | e-mail que vai receber (pode ser o mesmo) |

## Passo 6: responder as perguntas
1. Aba **Actions** > **Configurar meu perfil** > **Run workflow**.
2. Escreva a idade, **marque as caixinhas** das áreas (quantas quiser; nenhuma = todas), escolha a
   escolaridade, o salário mínimo e informe cidade e estado.
3. Clique no botão verde **Run workflow** e espere o ✅.

## Passo 7: testar
1. Aba **Actions** > **Aviso diário de concursos** > **Run workflow**.
2. A primeira vez pode demorar vários minutos.
3. Veja sua caixa de entrada (e o spam).

Depois disso é automático. O horário pode atrasar um pouco, é normal no GitHub.

## Deu erro (❌)?
Clique na execução, depois no passo vermelho, e copie a mensagem para pedir ajuda.
- `Username and Password not accepted`: confira `EMAIL_REMETENTE` e `SENHA_APP`.
- `Cidade ... não encontrada`: rode o perfil de novo com a cidade escrita certinha.
- Erro no `git push`: **Settings > Actions > General > Workflow permissions > Read and write permissions**.

## Limitações (importante)
- O filtro de região usa as cidades da sua "região imediata" (IBGE) e só mostra concursos que citam uma delas.
  Concursos nacionais que não citam as cidades no texto ficam de fora.
- Idade, área e dificuldade são **estimativas automáticas**. O edital é o que vale.
- O botão "Ver edital" abre a página da notícia, onde ficam os arquivos do edital.
- O JC Concursos é lido só pelas notícias recentes.
- Se um site mudar de formato, o buscador precisará de ajuste.
- O salário informado pelos sites é o **maior** do concurso ("até R$ ..."); alguns cargos podem pagar menos.
  Concursos sem salário informado continuam aparecendo.
- No máximo 20 concursos por e-mail; o restante vai nos dias seguintes.
