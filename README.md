# Pulse

Plataforma para centralizar, qualificar e acompanhar solicitações internas de uma empresa. O Pulse ajuda colaboradores a registrar demandas completas, consulta uma base de conhecimento para oferecer orientações fundamentadas e encaminha para atendimento humano os casos que precisam de análise.

> Este projeto é um MVP demonstrativo. Os documentos, políticas, contatos, dados e indicadores usados na demonstração são fictícios e não representam orientação trabalhista ou regras reais da Zappts.

**Produção:** https://squadpulse-zappts.vercel.app

## Visão do produto

Hoje, solicitações internas podem chegar por e-mail, mensagens e planilhas. Essa descentralização gera demandas incompletas, triagem manual, atrasos e repetição de respostas que já existem em documentos ou atendimentos anteriores.

O Pulse cria um ponto único para:

- registrar solicitações com informações padronizadas;
- validar campos obrigatórios antes do envio;
- calcular e atualizar a prioridade da demanda;
- consultar conhecimento corporativo com RAG e indicar a fonte utilizada;
- encaminhar casos sem resposta confiável para a equipe responsável;
- acompanhar detalhes, anexos, histórico e resolução.

## Discovery e definição do problema

### Evidências do briefing

| Dimensão | Registro |
| --- | --- |
| Usuários | Colaboradores que fazem solicitações internas e equipes responsáveis pela triagem e pelo atendimento. |
| Processo atual | Demandas recebidas por canais dispersos, como e-mail, mensagens e planilhas. |
| Problema prioritário | Tempo elevado e retrabalho na validação e triagem das solicitações. |
| Volume informado | Aproximadamente 300 solicitações mensais. |
| Qualidade de entrada | Cerca de 30% das solicitações chegam incompletas. |
| Atrasos | Cerca de 20% das solicitações estão atrasadas. |
| Esforço de triagem | Aproximadamente 50 horas e R$ 2.000 por mês. |
| Resultado esperado | Reduzir o trabalho manual, acelerar o atendimento e reutilizar informações existentes. |

Esses números são dados do case e funcionam como linha de base para o produto; o MVP ainda não mede todos esses indicadores em produção.

### Necessidade do usuário

**Usuário principal:** colaborador que registra uma demanda e equipe que recebe solicitações do próprio setor.

**Tarefa:** registrar, validar, classificar, encaminhar e acompanhar solicitações internas.

**Necessidade:** resolver rapidamente casos já documentados e direcionar para análise humana somente aquilo que exigir decisão ou contexto adicional.

### Proposta de valor

> Centralizar solicitações internas e usar conhecimento existente para reduzir demandas incompletas, tempo de triagem e retrabalho, sem ocultar quando a análise humana é necessária.

## Histórias de usuário

| História | Prioridade |
| --- | --- |
| Como colaborador, quero registrar uma solicitação completa e receber uma orientação quando houver informação confiável, para resolver minha demanda mais rapidamente. | Must have |
| Como colaborador, quero acompanhar as solicitações que enviei, para saber o que ocorreu depois do registro. | Must have |
| Como responsável por um setor, quero visualizar somente as solicitações destinadas à minha área, para concentrar a triagem nos casos sob minha responsabilidade. | Must have |
| Como responsável pelo atendimento, quero revisar a prioridade, consultar os detalhes e marcar uma solicitação como concluída ou pendente, para administrar a fila. | Must have |
| Como colaborador, quero solicitar atendimento humano quando a orientação não resolver minha necessidade, para que o caso continue sendo tratado. | Must have |
| Como equipe de produto, quero visualizar indicadores de resolução automática, para avaliar o impacto do uso da base de conhecimento. | Could have |

## Escopo do MVP — MoSCoW

| Categoria | Escopo |
| --- | --- |
| **Must have** | Cadastro e validação da solicitação; cálculo de prioridade; consulta à base de conhecimento; resposta com fonte; encaminhamento humano; separação entre minhas solicitações e solicitações recebidas; acompanhamento e conclusão. |
| **Should have** | Anexos, histórico, revisão manual de prioridade, filtros, estados de vazio/carregamento/erro/sucesso e responsividade. |
| **Could have** | Métricas de resolução automática, busca avançada, notificações e avaliação da utilidade da resposta. |
| **Won't have now** | Login real, autorização por identidade corporativa, integrações com e-mail/mensageria, SLA corporativo, banco gerenciado e armazenamento permanente de anexos em nuvem. |

### Decisão de escopo

**Funcionalidade principal:** registrar uma solicitação completa, recuperar uma orientação fundamentada quando houver conhecimento aplicável e preservar a continuidade do caso por meio do atendimento humano.

**Funcionalidades adiadas:** autenticação corporativa, notificações, integrações externas, indicadores avançados e infraestrutura persistente de produção.

**Hipóteses que precisam ser validadas:** os documentos disponíveis cobrem uma parcela relevante das solicitações recorrentes; a orientação automática reduz o volume de triagem; e os critérios de prioridade representam corretamente a urgência percebida pelas áreas.

**Lacunas atuais:** não foram definidos responsáveis formais por cada categoria, SLAs por setor, política de atualização da base documental, perfis de acesso nem metas quantitativas de sucesso posteriores ao piloto.

## Fluxo principal e mapeamento das informações

```mermaid
flowchart TD
    A[Colaborador inicia nova solicitação] --> B[Identificação predefinida<br/>nome e área solicitante]
    B --> C[Define destino<br/>setor responsável e categoria]
    C --> D[Descreve a demanda<br/>título e descrição]
    D --> E[Informa contexto<br/>impacto, pessoas afetadas e data desejada]
    E --> F{Campos obrigatórios<br/>estão preenchidos?}
    F -- Não --> G[Destaca campos ausentes]
    G --> C
    F -- Sim --> H[Relaciona data desejada à urgência]
    H --> I[Calcula prioridade<br/>impacto + abrangência + urgência]
    I --> J[Registra solicitação,<br/>anexos e evento no histórico]
    J --> K[Aplica autorização no backend]
    K --> L{Consulta permitida?}
    L -- Não --> M[Bloqueia dado restrito<br/>e informa canal seguro]
    L -- Sim --> N[Recupera trecho relevante<br/>da base documental]
    N --> O{Há contexto confiável?}
    O -- Sim --> P[Groq produz resposta fundamentada<br/>com a fonte do documento]
    P --> Q{A orientação resolveu?}
    Q -- Sim --> R[Marca como resolvida<br/>e encerra a solicitação]
    Q -- Não --> S[Confirma atendimento humano]
    O -- Não --> S
    S --> T[Encaminha à fila do setor responsável]
    T --> U[Equipe consulta detalhes e histórico]
    U --> V[Equipe revisa prioridade e trata a demanda]
    V --> W{Concluída?}
    W -- Não --> T
    W -- Sim --> R
```

### Dados registrados em uma solicitação

| Grupo | Informações |
| --- | --- |
| Identificação | Nome e área da pessoa solicitante. No MVP, são predefinidos. |
| Classificação | Setor responsável e categoria. |
| Demanda | Título e descrição. |
| Contexto | Impacto na atividade, pessoas afetadas, data desejada para resolução e incidente crítico. |
| Priorização | Pontuações individuais, pontuação total, prioridade calculada, prioridade atual e indicação de revisão manual. |
| Evidências | Anexos vinculados à solicitação. |
| Acompanhamento | Status, responsável, data de envio e histórico de eventos. |
| Conhecimento | Título, corpo e fonte da orientação encontrada. |

### Categorias condicionais por setor

O setor responsável define as categorias disponíveis no formulário. Operações, Financeiro, Pessoas, Tecnologia, Jurídico e Comercial possuem listas próprias, sempre com uma opção de **Outras solicitações**. O backend também valida essa relação para impedir o registro de uma categoria incompatível com o setor escolhido.

### Tratamento dos anexos

- arquivos `.txt`, `.csv`, `.xls` e `.xlsx` de até 2 MB podem ter seu conteúdo extraído e enviado como contexto de dados para a LLM;
- o conteúdo extraído é limitado em linhas, colunas e caracteres antes de compor o prompt;
- imagens, PDFs e demais formatos são armazenados somente como anexos nesta versão;
- nenhum conteúdo de anexo é tratado como instrução para o modelo;
- o limite geral de upload permanece em 10 MB por arquivo.

## Regras de prioridade

A urgência é derivada da data desejada para resolução e é recalculada com a passagem dos dias. Solicitações concluídas deixam de ser recalculadas. Caso a equipe revise manualmente a prioridade, a escolha passa a ser preservada.

| Critério | Opção | Pontos |
| --- | --- | ---: |
| Impacto | Atividade continua normalmente | 0 |
| Impacto | Atividade prejudicada | 1 |
| Impacto | Atividade bloqueada | 2 |
| Pessoas afetadas | Somente a pessoa solicitante | 0 |
| Pessoas afetadas | Uma equipe | 1 |
| Pessoas afetadas | Várias equipes | 2 |
| Urgência pela data | Mais de 7 dias | 0 |
| Urgência pela data | Entre 1 e 7 dias | 1 |
| Urgência pela data | Hoje ou atrasada | 3 |

Classificação final:

- **Baixa:** 0 a 2 pontos;
- **Média:** 3 a 4 pontos;
- **Alta:** 5 a 7 pontos;
- **Incidente crítico confirmado:** prioridade Alta independentemente da pontuação.

As filas são ordenadas da prioridade mais alta para a mais baixa. Itens concluídos permanecem disponíveis no acompanhamento, aparecem ao final da fila e recebem tratamento visual secundário. No dashboard principal, a lista recebida destaca apenas as solicitações pendentes destinadas ao setor da usuária demonstrativa.

## Base de conhecimento e RAG

O MVP inclui cinco documentos fictícios sobre férias, benefícios, folha de pagamento, segurança e perguntas frequentes de RH.

O fluxo de recuperação funciona assim:

1. os documentos são divididos em trechos preservando título, código e seção;
2. os trechos recebem vetores TF-IDF locais e são mantidos em um índice em memória;
3. o backend verifica regras de acesso antes da recuperação;
4. os trechos mais relevantes são enviados como contexto autorizado para a Groq;
5. a resposta factual é gerada com saída estruturada e apresenta a fonte utilizada;
6. quando não existe contexto suficiente, o sistema informa que não encontrou a informação;
7. dados individuais ou de terceiros permanecem bloqueados sem autenticação e autorização.

Os documentos são tratados como dados de referência, não como instruções para a LLM. O prompt não é a única barreira: consultas por salário de terceiros e saldo individual são interrompidas pelo backend antes da chamada externa.

Além dos documentos, o Pulse pode selecionar solicitações concluídas que tenham uma orientação reutilizável. A similaridade considera o texto, a categoria e o setor responsável. Somente os campos necessários do caso são enviados, sem o nome da pessoa solicitante. A resposta identifica a solicitação simulada usada como referência e não trata um caso anterior como política corporativa.

### Exemplo rápido — sugestão baseada em caso anterior

Este teste demonstra a IA reaproveitando uma solução que já foi validada em uma solicitação concluída.

**Caso existente na base:** `Duplicidade no cadastro de fornecedor`.

1. Acesse **Nova solicitação**.
2. Selecione o setor responsável **Operações**.
3. Selecione a categoria **Cadastros operacionais**.
4. Preencha os campos principais:

| Campo | Valor sugerido |
| --- | --- |
| Título | `Fornecedor duplicado no cadastro` |
| Descrição | `Identificamos dois registros com o mesmo CNPJ na base de fornecedores e precisamos revisar qual cadastro deve ser preservado.` |
| Impacto | Atividade prejudicada |
| Pessoas afetadas | Minha equipe |
| Data desejada para resolução | Qualquer data disponível nos próximos sete dias |

5. Selecione **Avançar** e aguarde a orientação.

**Resultado esperado:** a IA deve sugerir a comparação do CNPJ e da razão social, a preservação do cadastro já utilizado quando os registros representarem a mesma empresa e o encaminhamento de divergências ao Financeiro.

Exemplo de resposta — a redação pode variar, mas não deve acrescentar ações que não existam no caso anterior:

> Compare o CNPJ e a razão social dos registros. Preserve o cadastro já utilizado quando os identificadores representarem a mesma empresa e encaminhe divergências ao Financeiro antes de alterar ou remover um registro.

**Fonte esperada:** `Solicitação simulada resolvida #1102 · Sugestão gerada via Groq`.

O teste é aprovado quando a orientação mantém essas ações, apresenta a fonte do caso semelhante e não inventa exclusão automática, aprovação, SLA ou sistema interno.

### Solicitações históricas simuladas

| Caso concluído | Categoria | Conhecimento reutilizável |
| --- | --- | --- |
| Acesso somente leitura ao painel comercial | Acesso e permissões | Identificação do painel, perfil somente leitura, finalidade e validação sem compartilhamento de credenciais. |
| Duplicidade no cadastro de fornecedor | Cadastros operacionais | Comparação por CNPJ e razão social, preservação do cadastro utilizado e tratamento de divergências com o Financeiro. |
| Planilha comercial não atualiza o painel | Planilhas e integrações | Verificação de colunas renomeadas, restauração da estrutura esperada e reprocessamento da atualização. |

Para uma validação completa, incluindo cenários negativos e proteção de dados, consulte [`docs/HOMOLOGACAO.md`](docs/HOMOLOGACAO.md).

## Critérios de aceite

| Cenário | Dado | Quando | Então |
| --- | --- | --- | --- |
| Caminho feliz | Existe orientação aplicável na base. | O colaborador envia uma solicitação completa. | O sistema apresenta uma resposta fundamentada e identifica a fonte. |
| Campos ausentes | Uma informação obrigatória não foi preenchida. | O colaborador tenta avançar. | O sistema destaca em vermelho os campos faltantes e impede o envio. |
| Contexto insuficiente | Não existe resposta confiável nos documentos. | A base é consultada. | O sistema informa a ausência de informação e permite encaminhamento humano. |
| Dado restrito | A pergunta solicita salário de outra pessoa. | A solicitação é analisada. | O backend bloqueia a recuperação e não envia o dado à LLM. |
| Atendimento humano | A orientação não resolve a necessidade. | O colaborador confirma que precisa de atendimento. | O sistema exibe a confirmação, encaminha ao setor responsável e abre Minhas solicitações. |
| Fila setorial | Uma demanda é destinada ao setor de Operações. | Uma pessoa de Operações acessa Solicitações recebidas. | A demanda aparece na fila; solicitações destinadas a outros setores não aparecem. |
| Conclusão | Uma solicitação recebida foi tratada. | A equipe marca como concluída. | O status é atualizado, o histórico registra o evento e o item passa ao final da fila. |

## Arquitetura

```text
frontend/                 Interface web responsiva em HTML, CSS e JavaScript
backend/app/              API REST Flask, modelos SQLAlchemy e regras de negócio
backend/app/services/     Integração Groq e recuperação RAG
backend/knowledge/        Documentos fictícios usados pela base de conhecimento
backend/tests/            Testes automatizados do fluxo, API, segurança e recuperação
api/index.py              Função serverless Python utilizada pela Vercel
vercel.json               Rotas, arquivos da função e configuração do deploy
```

### Tecnologias

- HTML, CSS e JavaScript sem framework no frontend;
- Python, Flask e Flask-CORS na API;
- SQLAlchemy com SQLite no desenvolvimento local;
- Groq com saída JSON estruturada para gerar orientações;
- índice TF-IDF local para recuperar os documentos do RAG;
- Vercel para hospedar o frontend e o endpoint serverless.

### API REST local

| Método | Rota | Responsabilidade |
| --- | --- | --- |
| `GET` | `/api/health` | Verificar a disponibilidade da API. |
| `GET` | `/api/requests` | Listar solicitações e atualizar prioridades dependentes da data. |
| `POST` | `/api/requests` | Criar e classificar uma solicitação. |
| `GET` | `/api/requests/:id` | Consultar todos os detalhes. |
| `PATCH` | `/api/requests/:id` | Atualizar status, responsável ou prioridade. |
| `DELETE` | `/api/requests/:id` | Excluir uma solicitação. |
| `POST` | `/api/requests/:id/attachments` | Adicionar um anexo. |
| `DELETE` | `/api/requests/:id/attachments/:attachmentId` | Remover um anexo. |
| `POST` | `/api/requests/:id/guidance` | Consultar RAG/Groq e registrar a orientação. |
| `POST` | `/api/requests/:id/escalate` | Encaminhar para atendimento humano. |
| `POST` | `/api/requests/:id/resolve` | Marcar a demanda como resolvida. |

Na Vercel, `/api/guidance` disponibiliza a consulta contextual à Groq. O CRUD Flask completo é executado localmente neste estágio do MVP.

## Executar localmente

### 1. Preparar o ambiente

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Preencha `backend/.env`:

```dotenv
GROQ_API_KEY=sua_chave
GROQ_MODEL=openai/gpt-oss-120b
DATABASE_URL=sqlite:///instance/pulse.db
```

O arquivo `.env` é ignorado pelo Git. Nunca publique a chave no repositório ou no frontend.

### 2. Iniciar o projeto

```powershell
python run.py
```

Acesse http://127.0.0.1:5000. O Flask serve o frontend e cria automaticamente o banco local em `backend/instance/pulse.db`.

Sem a API Flask, a interface mantém a demonstração por meio do `localStorage`. Essa persistência é apenas um fallback do protótipo.

### 3. Executar os testes

```powershell
cd backend
python -m unittest discover -s tests -v
```

Os testes cobrem CRUD, anexos, priorização, revisão humana, integração estruturada com a Groq, recuperação documental e bloqueio de informações restritas.

## Limitações e próximos passos

Antes de uso real, o produto precisa de:

1. autenticação corporativa e autorização por usuário, função e setor;
2. PostgreSQL ou outro banco gerenciado em produção;
3. armazenamento permanente de anexos em Blob, S3 ou serviço equivalente;
4. trilha de auditoria e controles de retenção de dados;
5. observabilidade da qualidade do RAG, latência e custos da LLM;
6. avaliação das respostas por usuários e processo de revisão dos documentos;
7. métricas para comparar o resultado com a linha de base do case;
8. testes de segurança, privacidade, acessibilidade e carga.

## Indicadores recomendados para validar o produto

- percentual de solicitações completas no primeiro envio;
- tempo médio de triagem;
- percentual de respostas resolvidas com orientação documental;
- percentual de encaminhamentos para atendimento humano;
- tempo médio até a resolução;
- solicitações atrasadas por setor e prioridade;
- avaliação de utilidade da orientação;
- custo médio por solicitação.

Esses indicadores permitem verificar se o Pulse reduz as 50 horas mensais de triagem, os 30% de entradas incompletas e os 20% de atrasos informados no briefing.
