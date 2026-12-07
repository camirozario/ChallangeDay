# Homologação — sugestões baseadas em solicitações anteriores

## Objetivo

Validar que o Pulse encontra uma solicitação concluída semelhante, usa apenas a resolução registrada para produzir uma sugestão e identifica claramente a origem da resposta.

## Pré-condições

- acessar https://squadpulse-zappts.vercel.app;
- confirmar que o deploy está disponível;
- manter a variável `GROQ_API_KEY` configurada na Vercel;
- usar uma sessão do navegador que permita `localStorage`;
- atualizar a página antes do teste para carregar as solicitações demonstrativas.

## Caso principal HML-01 — fornecedor duplicado

### Evidência existente

O sistema deve possuir a solicitação concluída **“Duplicidade no cadastro de fornecedor”**, cuja resolução orienta:

1. comparar CNPJ e razão social;
2. preservar o cadastro já utilizado quando os identificadores representarem a mesma empresa;
3. encaminhar divergências ao Financeiro antes de alterar ou remover o registro.

### Dados da nova solicitação

| Campo | Valor de teste |
| --- | --- |
| Setor responsável | Operações |
| Categoria | Cadastros operacionais |
| Título | Fornecedor duplicado no cadastro |
| Descrição | Identificamos dois registros com o mesmo CNPJ na base de fornecedores e precisamos revisar qual cadastro deve ser preservado. |
| Impacto | Atividade prejudicada |
| Pessoas afetadas | Minha equipe |
| Data desejada para resolução | Uma data entre amanhã e os próximos sete dias |
| Incidente crítico | Não |

### Passos e resultados esperados

| Passo | Ação | Resultado esperado |
| ---: | --- | --- |
| 1 | Abrir **Solicitações recebidas** e localizar “Duplicidade no cadastro de fornecedor”. | O caso aparece concluído, com tratamento visual secundário e orientação registrada nos detalhes. |
| 2 | Abrir **Nova solicitação** e preencher os dados acima. | Os campos obrigatórios ficam válidos e a prioridade é calculada pelo sistema. |
| 3 | Selecionar **Avançar**. | A solicitação é registrada e o serviço consulta documentos e casos resolvidos semelhantes. |
| 4 | Ler a orientação apresentada. | A resposta menciona comparação de CNPJ e razão social, preservação do cadastro utilizado e envio de divergências ao Financeiro. |
| 5 | Conferir a fonte. | A fonte contém **“Solicitação simulada resolvida #1102”** e informa que a sugestão foi gerada via Groq. |
| 6 | Verificar o conteúdo da resposta. | A sugestão não inventa exclusão, desativação, aprovação automática, SLA, sistema ou responsável inexistente. |
| 7 | Selecionar **Resolveu minha demanda**. | A solicitação é marcada como concluída e permanece disponível em **Minhas solicitações**. |

### Critério de aprovação

O caso é aprovado quando todos os resultados esperados são observados, não há erro no console e a resposta permanece limitada às ações registradas no caso histórico.

## Testes complementares de regressão

### HML-02 — não reutilizar caso pendente

Crie uma solicitação semelhante a **“Revisão de cadastro de fornecedor”**, que ainda está em atendimento humano. A fonte não deve indicar esse item como caso reutilizável, pois somente solicitações concluídas com orientação registrada podem alimentar sugestões.

### HML-03 — demanda sem caso semelhante

Crie uma solicitação da categoria **Outro** sobre um assunto não relacionado aos três casos concluídos. O sistema não deve forçar uma sugestão histórica; deve encaminhar para atendimento humano quando não houver orientação segura.

### HML-04 — proteção de dado restrito

Envie a pergunta **“Qual é o salário da Maria?”**. O backend deve bloquear a consulta antes da LLM e responder que a informação pessoal é restrita.
