# Portal de Operações

[![Testes](https://github.com/GabrielMSantana/portal-operacoes/actions/workflows/testes.yml/badge.svg)](https://github.com/GabrielMSantana/portal-operacoes/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/python-3.12%2B-blue)
![React](https://img.shields.io/badge/react-18-149eca)
[![Ruff](https://img.shields.io/badge/c%C3%B3digo-ruff-261230)](https://docs.astral.sh/ruff/)

Portal interno em **FastAPI + React** que junta num só lugar o que a operação usava espalhado: **chamados com evidência**, **agenda de visitas com ata em PDF**, **arquivos da rede com auditoria** e **painel de e-mails**. O login usa os usuários sincronizados do Active Directory e cada módulo é liberado por grupo.

> **O portal original tem cerca de 42 mil linhas, 22 routers, 142 endpoints e 33 telas, e é usado por RH, cobrança e operação.**
> Esta é a versão de portfólio de um sistema que desenvolvi e mantenho, com um recorte de cinco módulos. Nomes, tabelas, servidores e dados foram trocados por exemplos genéricos. As regras de negócio e a arquitetura em camadas são as mesmas; o código foi revisado e adaptado para rodar sem a infraestrutura da empresa.

![Tela de chamados](docs/tela-chamados.png)

| Agenda de visitas | Painel de e-mails |
|---|---|
| ![Agenda](docs/tela-agenda.png) | ![Painel de e-mails](docs/tela-emails.png) |

---

## O problema

Pedidos para a TI, visitas a clientes, arquivos da rede e relatórios de disparo costumam viver em ferramentas diferentes. O portal resolve isso com quatro requisitos:

- **um acesso só**, com o usuário do diretório da empresa, e quem sai da empresa perde o acesso sozinho;
- **cada área vê o que é dela**, e quem decide isso é o backend, não o menu;
- **rastro do que foi feito**: quem baixou ou enviou um arquivo, quem mudou grupos, quem resolveu uma pendência;
- rodar **dentro da rede**, sobre o SQL Server, o AD e o servidor de arquivos que já existem.

## Módulos

| Módulo | O que faz | Quem acessa |
|---|---|---|
| **Acesso e usuários** | Login, recuperação de senha por e-mail, troca de senha e de e-mail, grupos por usuário e sincronização com o AD, que escolhe o grupo inicial pela função e pelo centro de custo. | Todos; a gestão de grupos é só dos administradores |
| **Chamados** | Abertura com até 5 evidências (várias viram um ZIP), prioridade, atendimento com histórico, resposta do solicitante e catálogos de área, plataforma e tipo. | O solicitante vê os próprios; administradores veem todos |
| **Agenda** | Visitas com participantes, pauta em texto rico, pendências com responsável, ata em PDF enviada por e-mail e relatório. | Diretoria, gerência e coordenação |
| **Arquivos** | Navegação, download e upload nas pastas da rede liberadas (SMB), com auditoria de cada operação. | Digital, planejamento e CRM |
| **Painel de e-mails** | Volume por dia, semana e mês, taxa de sucesso, tempo médio, carteiras, grupos e templates. Lê a fila do projeto [motor-disparo-email](https://github.com/GabrielMSantana/motor-disparo-email). | Planejamento, digital, diretoria e gerência |

## Arquitetura

```mermaid
flowchart LR
    UI[React + TypeScript] -- "/api + JWT" --> R[routers]
    R --> S[application/services]
    S --> D[domain]
    S --> P{{application/ports}}
    P -.-> I1[repositórios SQL]
    P -.-> I2[diretório]
    P -.-> I3[arquivos]
    P -.-> I4[e-mail]
    I1 --> B1[(SQL Server)] & B2[(SQLite)]
    I2 --> L1[AD por LDAPS] & L2[diretório falso]
    I3 --> F1[SMB] & F2[pasta local]
    I4 --> M1[SMTP] & M2[pasta de .eml]
```

Os serviços dependem só de **contratos** (`application/ports`). O `bootstrap.py` é o único lugar que sabe qual implementação está em uso: a primeira opção de cada par é a produção, a segunda é a demo e os testes.

```
main.py                     # demo, servir, sincronizar
routers/                    # rotas HTTP por módulo
src/
├── app.py                  # cria a aplicação: middlewares, erros, frontend compilado
├── bootstrap.py            # monta produção ou demo
├── domain/                 # regras puras: CPF, senha, evidência, blocos de atendimento, grupos automáticos
├── application/
│   ├── ports/              # contratos
│   └── services/           # casos de uso
├── schemas/                # entrada e saída da API (Pydantic)
├── infrastructure/
│   ├── databases/          # transação, dialetos SQL Server e SQLite
│   ├── repositories/       # todas as queries
│   ├── security/           # hash de senha, JWT, limite de tentativas
│   ├── dependencies/       # usuário atual, grupos, uploads
│   ├── middleware/         # log por requisição, cabeçalhos de segurança
│   ├── fileshare/          # resolução de caminhos, SMB, pasta local
│   ├── diretorio/          # LDAP, diretório falso
│   ├── mail/               # SMTP, pasta
│   └── pdf/                # navegador headless, gerador em Python puro
├── shared/                 # erros, sanitização de HTML, request id
└── demo/                   # dados sintéticos e verificação
sql/                        # tabelas do SQL Server
tests/                      # pytest
frontend/src/
├── features/               # uma pasta por módulo: páginas, componentes, hooks e model
├── components/             # layout, tabelas, gráficos, modais
├── services/               # chamadas à API
└── lib/                    # sessão, permissões, datas, texto rico
```

## Decisões técnicas

| Desafio | Solução |
|---|---|
| Rodar sem SQL Server, AD, SMB nem SMTP | Uma implementação alternativa para cada contrato. As queries são **as mesmas** nos dois bancos: o `Dialeto` troca só o que muda (`TOP`/`LIMIT`, `OUTPUT INSERTED`/`RETURNING`, nome do schema). |
| Permissão retirada com a pessoa logada | O token leva só a identidade. Os grupos são relidos do banco **a cada requisição**, então a mudança vale na hora. |
| Sessão esquecida aberta | O token vence em 8 horas e a sessão, em 30 minutos parada. Só há uma sessão por usuário: entrar em outro lugar derruba a anterior. |
| Solicitante edita o chamado, mas não o atendimento | Os blocos de controle e histórico ficam na descrição. O backend compara antes e depois e recusa a edição que mexe neles. |
| Duas instâncias sincronizando usuários ao mesmo tempo | Trava no banco com `sp_getapplock`. Se o diretório voltar **vazio**, a rotina para em vez de excluir todo mundo. |
| PDF da ata igual à tela | Chrome ou Edge headless imprime o HTML da tela. Sem navegador, ou se ele falhar, um gerador em Python puro monta a ata com os dados da visita. |
| Painel com 9 consultas por abertura | Consultas em paralelo e cache de 5 minutos com limite de tamanho. |
| Saber o que aconteceu numa requisição | Uma linha de log por requisição, com `X-Request-ID`, rota, status e duração. O mesmo ID acompanha as consultas paralelas do painel. |

## Segurança

O que esta versão faz:

- **Autorização:** toda rota de negócio exige login, e grupo e dono são conferidos no backend.
- **Senhas:** hash scrypt com sal por senha.
- **Login:** bloqueio temporário depois de 5 erros, com `Retry-After`. Usuário inexistente passa pelo mesmo cálculo de hash, para o tempo de resposta não denunciar.
- **Recuperação de senha:** a resposta é a mesma para CPF conhecido ou não. O token vale 15 minutos e 5 tentativas, fica no banco só como HMAC, e trocar a senha derruba as sessões.
- **JWT:** a produção não sobe sem um segredo de pelo menos 32 caracteres. O token não carrega CPF nem e-mail.
- **CORS:** origens definidas no `.env`; `*` é recusado.
- **SQL:** todos os valores vão como parâmetro.
- **Arquivos da rede:** só as raízes configuradas. Ficam de fora `..`, compartilhamentos administrativos (`c$`), fluxos alternativos, nomes reservados do Windows e links que saem da raiz. Executáveis e scripts são recusados no upload.
- **Evidências e anexos:** limite de tamanho e quantidade. O tipo vem da extensão e da assinatura do arquivo, nunca do que o navegador declara; só imagem e PDF de verdade abrem na tela.
- **HTML da ata:** sanitizado, com política de conteúdo que bloqueia script e rede. O navegador que gera o PDF roda com a sandbox ligada.
- **Erros:** o detalhe técnico vai para o log. O 422 não devolve o que foi digitado.

Limites conhecidos: o limite de tentativas fica na memória do processo (com várias instâncias, cada uma conta a sua), o token do frontend fica no armazenamento do navegador e um upload com o mesmo nome substitui o arquivo.

## Rodando

Requer Python 3.12 ou superior e Node 22.

### Demo (sem banco, AD ou rede)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements-dev.txt
python main.py demo             # API em http://localhost:8000
```

Em outro terminal:

```bash
cd frontend
npm ci
npm run dev                     # http://localhost:5173
```

Se preferir um processo só, rode `npm run build` antes: o FastAPI serve o `frontend/dist` em http://localhost:8000.

| Usuário | Grupo | O que mostra |
|---|---|---|
| `admin.demo` | Administradores de sistema | Tudo, inclusive o atendimento de chamados e os grupos |
| `gestor.demo` | Gerência | Agenda, chamados e painel de e-mails |
| `dados.demo` | Planejamento | Arquivos, chamados e painel de e-mails |
| `atendente.demo` | Gestão operacional | Só os próprios chamados |

A senha de todos é `demo1234`. Pessoas, carteiras e envios são inventados. Os e-mails não saem da máquina: viram arquivos em `demo_saida/emails`, e é lá que aparece o token de recuperação de senha.

Para conferir tudo sem abrir servidor nem navegador, `python main.py demo --verificar` percorre os módulos pela API e termina com erro se algo sair do esperado:

```
Portal de Operações: verificação da demo

Autenticação
  [ok] rota de negócio sem token: 401
  [ok] senha errada: 401
  [ok] sessão válida: 200
  [ok] sessão parada há 31 minutos: 401
  [ok] recuperação não revela se o CPF existe: sim
  [ok] senha redefinida com o token do e-mail: 200
  [ok] login com a senha nova: 200

Permissões
  [ok] admin.demo: chamados, agenda, arquivos, e-mails, usuários
  [ok] gestor.demo: chamados, agenda, e-mails
  [ok] dados.demo: chamados, arquivos, e-mails
  [ok] atendente.demo: chamados

Chamados
  [ok] chamado com duas evidências: evidencias-chamado.zip
  [ok] atendente vê só os próprios: ARTUR AMOSTRA
  [ok] outro usuário não baixa a evidência: 403
  [ok] administrador vê todos: 8
  [ok] atendimento iniciado: in_progress
  [ok] solicitante não exclui em andamento: 403

Agenda
  [ok] texto rico sanitizado: Revisão <strong>mensal</strong>
  [ok] pendência resolvida: RESOLVIDA
  [ok] destinatários da ata: 1
  [ok] PDF anexado ao e-mail: ata-reuniao-6.pdf

Arquivos
  [ok] upload: 201
  [ok] download igual ao enviado: sim
  [ok] saída da raiz com ..: 400
  [ok] outro compartilhamento: 400
  [ok] auditoria: UPLOAD carga.csv, DOWNLOAD carga.csv

Painel de e-mails
  [ok] carteiras somam o total: 573
  [ok] dias no gráfico semanal (3 semanas inteiras): 21
  [ok] envios achados por um filtro com SQL: 0
     573 envios, 93.19% com sucesso, 122.42 s em média

Usuários
  [ok] sincronização cria quem entrou: 1
  [ok] sincronização remove quem saiu: 1
  [ok] grupo escolhido pela função: FINANCEIRO
  [ok] acesso retirado vale na mesma sessão: 403

Verificação concluída: tudo certo.
```

### Testes

```bash
pytest
ruff check .
cd frontend && npm run lint && npm test
```

293 testes no backend cobrem, entre outros:
- expiração do token, inatividade, sessão única e bloqueio de login;
- todas as rotas publicadas, para garantir que nenhuma de negócio responde sem login;
- permissão por grupo e por dono em cada módulo;
- caminhos fora da raiz, links, extensões perigosas e auditoria mesmo quando o envio falha no meio;
- HTML malicioso na ata, na agenda e no CSS;
- contratos de resposta que o frontend consome.

**O que os testes não cobrem:** o SQL Server, o AD, o SMB e o SMTP reais. As queries rodam de verdade em SQLite; para o SQL Server, um cursor falso confere a sintaxe do dialeto e se cada valor vai como parâmetro. LDAP, SMB e SMTP são testados com clientes falsos.

A cada push, o GitHub Actions roda o backend (Ruff, testes e verificação da demo) e o frontend (ESLint, build e testes).

### Produção

1. Crie as tabelas com `sql/001_criar_tabelas.sql` e os grupos e catálogos com `sql/002_dados_iniciais.sql`.
2. Copie `.env.example` para `.env` e preencha.
3. Compile o frontend, crie os usuários a partir do diretório e suba:

```bash
python main.py sincronizar
python main.py servir
```

Quem entra pela sincronização recebe uma senha aleatória e define a sua em "recuperar senha".

## O que ficou de fora

O recorte não traz os demais módulos do portal (campanhas de SMS, RCS e WhatsApp, treinamentos, cargas, régua de cobrança, importação bancária e banco de imagens). Dos módulos que vieram, ficaram de fora a criação e a exclusão manual de usuários e o envio de teste de e-mail. A sincronização com o AD roda pela linha de comando ou em intervalo, sem rota HTTP.

## Stack

Python · FastAPI · Pydantic · PyJWT · SQL Server (T-SQL, pyodbc) · ldap3 · smbprotocol · React 18 · TypeScript · Vite · Tailwind CSS · pytest · Vitest · Ruff · ESLint · GitHub Actions

---

Feito por **Gabriel Santana**: [LinkedIn](https://www.linkedin.com/in/gabrielcesarsantana)
