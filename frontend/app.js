(() => {
  "use strict";

  const STORAGE_KEY = "pulse-demo-requests-v4";
  const CURRENT_USER = { name: "Marina Alves", sector: "Operações", initials: "MA" };
  const SECTORS = ["Operações", "Financeiro", "Pessoas", "Tecnologia", "Jurídico", "Comercial"];
  const CATEGORIES_BY_SECTOR = {
    "Operações": [
      ["ops_access", "Acessos a painéis e relatórios"],
      ["ops_registration", "Cadastros operacionais"],
      ["ops_spreadsheet", "Planilhas e integrações"],
      ["ops_process", "Processos operacionais"],
      ["ops_other", "Outras solicitações"],
    ],
    "Financeiro": [
      ["fin_payment", "Pagamentos e contas"],
      ["fin_reimbursement", "Reembolsos"],
      ["fin_invoice", "Notas fiscais"],
      ["fin_cost_center", "Centro de custo"],
      ["fin_other", "Outras solicitações"],
    ],
    "Pessoas": [
      ["people_vacation", "Férias"],
      ["people_benefits", "Benefícios"],
      ["people_payroll", "Folha de pagamento e holerite"],
      ["people_registration", "Cadastro de pessoa colaboradora"],
      ["people_other", "Outras solicitações"],
    ],
    "Tecnologia": [
      ["tech_access", "Acessos e permissões"],
      ["tech_incident", "Incidentes e indisponibilidade"],
      ["tech_system", "Sistemas e integrações"],
      ["tech_equipment", "Equipamentos"],
      ["tech_other", "Outras solicitações"],
    ],
    "Jurídico": [
      ["legal_contract", "Contratos"],
      ["legal_review", "Análise jurídica"],
      ["legal_privacy", "Privacidade e proteção de dados"],
      ["legal_other", "Outras solicitações"],
    ],
    "Comercial": [
      ["sales_crm", "CRM e cadastro comercial"],
      ["sales_proposal", "Propostas e contratos comerciais"],
      ["sales_report", "Relatórios e indicadores"],
      ["sales_other", "Outras solicitações"],
    ],
  };
  const CATEGORY_LABELS = Object.fromEntries(Object.values(CATEGORIES_BY_SECTOR).flat());
  const LLM_TEXT_EXTENSIONS = new Set(["txt", "csv"]);
  const LLM_EXCEL_EXTENSIONS = new Set(["xls", "xlsx"]);
  const MAX_LLM_FILE_SIZE = 2 * 1024 * 1024;
  const routes = new Set(["dashboard", "new", "mine", "queue", "guidance"]);
  const state = {
    route: "dashboard",
    requests: [],
    selectedId: null,
    personalHistoryId: null,
    loading: true,
    error: "",
    mobileOpen: false,
    sidebarCollapsed: true,
    humanConfirmation: null,
    usingApi: false,
    pendingFiles: [],
    filters: { priority: "all", status: "all" },
  };

  const iconPaths = {
    pulse: "M3 12h4l2.5-7 5 14 2.5-7H21",
    home: "M3 11l9-8 9 8v10h-6v-6H9v6H3Z",
    plus: "M12 5v14M5 12h14",
    file: "M5 2h9l5 5v15H5ZM14 2v6h5M8 12h8M8 16h6",
    inbox: "M4 4h16v16H4ZM4 14h5l2 3h2l2-3h5",
    close: "M6 6l12 12M18 6 6 18",
    search: "M21 21l-5-5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0",
    check: "M5 12l4 4L19 6",
    alert: "M12 3 22 21H2ZM12 9v5M12 17h.01",
    upload: "M12 16V3m-5 5 5-5 5 5M3 16v5h18v-5",
    user: "M20 21a8 8 0 0 0-16 0M12 13a5 5 0 1 0 0-10 5 5 0 0 0 0 10Z",
    clock: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 7v5l3 2",
    arrow: "M5 12h14m-6-6 6 6-6 6",
    database: "M4 6c0 2 16 2 16 0S4 4 4 6Zm0 0v6c0 2 16 2 16 0V6m-16 6v6c0 2 16 2 16 0v-6",
    paperclip: "M8 12l6-6a3 3 0 0 1 4 4l-9 9a5 5 0 0 1-7-7L12 2",
    spark: "M12 2l3 7 7 3-7 3-3 7-3-7-7-3 7-3Z",
    people: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm13 10v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75",
    menu: "M3 6h18M3 12h18M3 18h18",
  };

  const icon = (name, className = "") =>
    `<svg class="icon ${className}" viewBox="0 0 24 24" aria-hidden="true"><path d="${iconPaths[name] || iconPaths.pulse}"></path></svg>`;

  const escapeHtml = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (character) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[character]);

  const nowIso = () => new Date().toISOString();
  const todayInputValue = () => {
    const today = new Date();
    const pad = (value) => String(value).padStart(2, "0");
    return `${today.getFullYear()}-${pad(today.getMonth() + 1)}-${pad(today.getDate())}`;
  };
  const dateInputWithOffset = (days) => {
    const date = new Date();
    date.setHours(12, 0, 0, 0);
    date.setDate(date.getDate() + days);
    const pad = (value) => String(value).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  };
  const formatDate = (value, includeTime = false) => {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return new Intl.DateTimeFormat("pt-BR", {
      day: "2-digit", month: "2-digit", year: includeTime ? "numeric" : undefined,
      hour: includeTime ? "2-digit" : undefined, minute: includeTime ? "2-digit" : undefined,
    }).format(date);
  };
  const formatDesiredDate = (value) => formatDate(/^\d{4}-\d{2}-\d{2}$/.test(value || "") ? `${value}T12:00:00` : value);

  const fileExtension = (name) => String(name || "").split(".").pop().toLowerCase();
  const isLlmInterpretableFile = (file) => {
    const extension = fileExtension(file.name);
    return (LLM_TEXT_EXTENSIONS.has(extension) || LLM_EXCEL_EXTENSIONS.has(extension))
      && Number(file.size || 0) <= MAX_LLM_FILE_SIZE;
  };
  const attachmentPurpose = (file) => {
    const extension = fileExtension(file.name);
    if (Number(file.size || 0) > MAX_LLM_FILE_SIZE && (LLM_TEXT_EXTENSIONS.has(extension) || LLM_EXCEL_EXTENSIONS.has(extension))) {
      return "Somente anexo · acima de 2 MB para leitura pela IA";
    }
    return isLlmInterpretableFile(file) ? "Interpretado pela IA" : "Somente anexo";
  };

  async function encodeFileForGuidance(file) {
    if (!isLlmInterpretableFile(file)) return null;
    const extension = fileExtension(file.name);
    if (LLM_TEXT_EXTENSIONS.has(extension)) {
      return { name: file.name, mimeType: file.type, content: (await file.text()).slice(0, 50000) };
    }
    const bytes = new Uint8Array(await file.arrayBuffer());
    let binary = "";
    const chunkSize = 0x8000;
    for (let index = 0; index < bytes.length; index += chunkSize) {
      binary += String.fromCharCode(...bytes.subarray(index, index + chunkSize));
    }
    return { name: file.name, mimeType: file.type, contentBase64: btoa(binary) };
  }

  const labels = {
    priority: { high: "Alta", medium: "Média", low: "Baixa" },
    status: {
      open: "Aberta", processing: "Consultando", guidance_found: "Orientação encontrada",
      human_review: "Pendente", resolved: "Concluída",
    },
    category: CATEGORY_LABELS,
    impact: { normal: "Atividade continua normalmente", impaired: "Atividade prejudicada", blocked: "Atividade bloqueada" },
    affectedPeople: { self: "Somente eu", team: "Minha equipe", multiple: "Várias equipes" },
    urgency: { wait: "Pode aguardar", week: "Precisa ser resolvido nesta semana", today: "Precisa ser resolvido hoje" },
  };

  const PRIORITY_RULES = {
    impact: { normal: 0, impaired: 1, blocked: 2 },
    affectedPeople: { self: 0, team: 1, multiple: 2 },
    urgency: { wait: 0, week: 1, today: 3 },
  };
  const PRIORITY_ORDER = { high: 0, medium: 1, low: 2 };

  function scoreCriterion(criterion, value) {
    return PRIORITY_RULES[criterion][value] ?? 0;
  }

  function classifyPriority(score, criticalIncident) {
    if (criticalIncident || score >= 5) return "high";
    if (score >= 3) return "medium";
    return "low";
  }

  function calculatePriority(values) {
    const impactScore = scoreCriterion("impact", values.impact);
    const affectedScore = scoreCriterion("affectedPeople", values.affectedPeople);
    const urgencyScore = scoreCriterion("urgency", values.urgency);
    const priorityScore = impactScore + affectedScore + urgencyScore;
    return {
      impactScore,
      affectedScore,
      urgencyScore,
      priorityScore,
      calculatedPriority: classifyPriority(priorityScore, values.criticalIncident),
    };
  }

  function urgencyFromDesiredDate(desiredDate) {
    const [year, month, day] = String(desiredDate || "").split("-").map(Number);
    if (!year || !month || !day) return "wait";
    const today = new Date();
    today.setHours(12, 0, 0, 0);
    const desired = new Date(year, month - 1, day, 12, 0, 0, 0);
    const daysRemaining = Math.ceil((desired - today) / 86400000);
    if (daysRemaining <= 0) return "today";
    if (daysRemaining <= 7) return "week";
    return "wait";
  }

  function isRequestOverdue(item) {
    if (!item.desiredDate || item.status === "resolved") return false;
    const [year, month, day] = String(item.desiredDate).split("-").map(Number);
    if (!year || !month || !day) return false;
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    return new Date(year, month - 1, day) < today;
  }

  function refreshTimeSensitiveRequest(item) {
    if (!item.desiredDate || item.status === "resolved") return item;
    const urgency = urgencyFromDesiredDate(item.desiredDate);
    const result = calculatePriority({ ...item, urgency });
    return {
      ...item,
      urgency,
      ...result,
      priority: item.priorityReviewed ? item.priority : result.calculatedPriority,
    };
  }

  function wasReceivedByHumanTeam(item) {
    if (item.status === "human_review") return true;
    return (item.history || []).some((entry) => {
      const event = String(entry.event || "").toLowerCase();
      return event.includes("atendimento humano") || event.includes("encaminhada para a equipe");
    });
  }

  function normalizeSector(value) {
    return String(value || "").trim().toLocaleLowerCase("pt-BR");
  }

  function migrateLegacyCategory(item) {
    const legacyBySector = {
      "Operações": { access: "ops_access", registration: "ops_registration", spreadsheet: "ops_spreadsheet", other: "ops_other" },
      "Tecnologia": { access: "tech_access", registration: "tech_other", spreadsheet: "tech_system", other: "tech_other" },
      "Financeiro": { finance: "fin_payment", other: "fin_other" },
      "Pessoas": { people: "people_other", other: "people_other" },
      "Jurídico": { other: "legal_other" },
      "Comercial": { other: "sales_other" },
    };
    return legacyBySector[item.targetSector]?.[item.category] || item.category;
  }

  function isReceivedByCurrentSector(item) {
    const wasCreatedByCurrentUser = item.requesterName === CURRENT_USER.name;
    return !wasCreatedByCurrentUser
      && normalizeSector(item.targetSector) === normalizeSector(CURRENT_USER.sector)
      && wasReceivedByHumanTeam(item);
  }

  function orderReceivedRequests(items) {
    return [...items].sort((first, second) => {
      const statusOrder = Number(first.status === "resolved") - Number(second.status === "resolved");
      if (statusOrder !== 0) return statusOrder;
      const priorityOrder = (PRIORITY_ORDER[first.priority] ?? 3) - (PRIORITY_ORDER[second.priority] ?? 3);
      if (priorityOrder !== 0) return priorityOrder;
      return new Date(second.createdAt) - new Date(first.createdAt);
    });
  }

  const additionalReceivedDemoRequests = (timestamp = nowIso()) => [
    {
      id: 1001, demoKey: "permissions-report", title: "Ajuste de permissão no relatório", requesterName: "Beatriz Lima", requesterSector: "Pessoas", targetSector: "Operações", category: "ops_access", desiredDate: dateInputWithOffset(0),
      description: "Precisamos liberar o relatório operacional para a liderança de Pessoas.", impact: "blocked", impactScore: 2,
      affectedPeople: "team", affectedScore: 1, urgency: "today", urgencyScore: 3, priorityScore: 6,
      calculatedPriority: "high", criticalIncident: false, priority: "high", status: "human_review", assignee: "Marina",
      attachments: [], guidance: null, history: [
        { id: 10011, event: "Solicitação criada pelo setor Pessoas", createdAt: timestamp },
        { id: 10012, event: "Encaminhada para a equipe", createdAt: timestamp },
      ], createdAt: timestamp, updatedAt: timestamp,
    },
    {
      id: 1002, demoKey: "supplier-registration", title: "Revisão de cadastro de fornecedor", requesterName: "Carlos Mendes", requesterSector: "Financeiro", targetSector: "Operações", category: "ops_registration", desiredDate: dateInputWithOffset(5),
      description: "O cadastro do novo fornecedor precisa ser revisado antes do próximo pagamento.", impact: "impaired", impactScore: 1,
      affectedPeople: "team", affectedScore: 1, urgency: "week", urgencyScore: 1, priorityScore: 3,
      calculatedPriority: "medium", criticalIncident: false, priority: "medium", status: "human_review", assignee: "Marina",
      attachments: [], guidance: null, history: [
        { id: 10021, event: "Solicitação criada pelo setor Financeiro", createdAt: timestamp },
        { id: 10022, event: "Encaminhada para a equipe", createdAt: timestamp },
      ], createdAt: timestamp, updatedAt: timestamp,
    },
    {
      id: 1003, demoKey: "commercial-spreadsheet", title: "Correção de integração da planilha", requesterName: "Juliana Rocha", requesterSector: "Comercial", targetSector: "Operações", category: "ops_spreadsheet", desiredDate: dateInputWithOffset(7),
      description: "A planilha comercial deixou de atualizar os dados no painel operacional.", impact: "impaired", impactScore: 1,
      affectedPeople: "multiple", affectedScore: 2, urgency: "week", urgencyScore: 1, priorityScore: 4,
      calculatedPriority: "medium", criticalIncident: false, priority: "medium", status: "resolved", assignee: "Marina",
      attachments: [], guidance: null, history: [
        { id: 10031, event: "Solicitação criada pelo setor Comercial", createdAt: timestamp },
        { id: 10032, event: "Encaminhada para a equipe", createdAt: timestamp },
        { id: 10033, event: "Demanda resolvida e encerrada", createdAt: timestamp },
      ], createdAt: timestamp, updatedAt: timestamp,
    },
    {
      id: 1101, demoKey: "resolved-readonly-dashboard", title: "Acesso somente leitura ao painel comercial", requesterName: "Lucas Nunes", requesterSector: "Comercial", targetSector: "Operações", category: "ops_access", desiredDate: dateInputWithOffset(-12),
      description: "A liderança comercial precisava consultar indicadores do painel sem permissão para editar dados.", impact: "impaired", impactScore: 1,
      affectedPeople: "team", affectedScore: 1, urgency: "today", urgencyScore: 3, priorityScore: 5,
      calculatedPriority: "high", criticalIncident: false, priority: "high", status: "resolved", assignee: "Marina",
      attachments: [], guidance: {
        title: "Solicitação de perfil somente leitura",
        body: "1. Confirmar qual painel e quais indicadores precisam ser consultados.\n2. Registrar que o perfil solicitado deve permitir somente leitura e informar a finalidade do acesso.\n3. Encaminhar a validação ao responsável pelo painel sem compartilhar credenciais.",
        source: "Solicitação simulada resolvida #1101",
      }, history: [
        { id: 11011, event: "Solicitação criada pelo setor Comercial", createdAt: timestamp },
        { id: 11012, event: "Encaminhada para a equipe", createdAt: timestamp },
        { id: 11013, event: "Orientação reutilizável registrada", createdAt: timestamp },
        { id: 11014, event: "Demanda resolvida e encerrada", createdAt: timestamp },
      ], createdAt: timestamp, updatedAt: timestamp,
    },
    {
      id: 1102, demoKey: "resolved-duplicate-supplier", title: "Duplicidade no cadastro de fornecedor", requesterName: "Fernanda Alves", requesterSector: "Financeiro", targetSector: "Operações", category: "ops_registration", desiredDate: dateInputWithOffset(-9),
      description: "O mesmo fornecedor aparecia duas vezes na base, com razão social semelhante e o mesmo CNPJ.", impact: "impaired", impactScore: 1,
      affectedPeople: "team", affectedScore: 1, urgency: "today", urgencyScore: 3, priorityScore: 5,
      calculatedPriority: "high", criticalIncident: false, priority: "high", status: "resolved", assignee: "Marina",
      attachments: [], guidance: {
        title: "Conferência de cadastro duplicado",
        body: "1. Comparar o CNPJ e a razão social dos dois registros.\n2. Preservar o cadastro já utilizado quando os identificadores representarem a mesma empresa.\n3. Encaminhar divergências de dados ao Financeiro antes de alterar ou remover um registro.",
        source: "Solicitação simulada resolvida #1102",
      }, history: [
        { id: 11021, event: "Solicitação criada pelo setor Financeiro", createdAt: timestamp },
        { id: 11022, event: "Encaminhada para a equipe", createdAt: timestamp },
        { id: 11023, event: "Orientação reutilizável registrada", createdAt: timestamp },
        { id: 11024, event: "Demanda resolvida e encerrada", createdAt: timestamp },
      ], createdAt: timestamp, updatedAt: timestamp,
    },
    {
      id: 1103, demoKey: "resolved-spreadsheet-columns", title: "Planilha comercial não atualiza o painel", requesterName: "Paula Martins", requesterSector: "Comercial", targetSector: "Operações", category: "ops_spreadsheet", desiredDate: dateInputWithOffset(-6),
      description: "A atualização parou depois que os nomes de duas colunas da planilha foram alterados.", impact: "impaired", impactScore: 1,
      affectedPeople: "multiple", affectedScore: 2, urgency: "today", urgencyScore: 3, priorityScore: 6,
      calculatedPriority: "high", criticalIncident: false, priority: "high", status: "resolved", assignee: "Marina",
      attachments: [], guidance: {
        title: "Restauração da estrutura da planilha",
        body: "1. Identificar as colunas renomeadas desde a última atualização válida.\n2. Restaurar os nomes e o formato esperados pelo modelo de importação.\n3. Reprocessar a atualização e conferir os indicadores antes de encerrar a solicitação.",
        source: "Solicitação simulada resolvida #1103",
      }, history: [
        { id: 11031, event: "Solicitação criada pelo setor Comercial", createdAt: timestamp },
        { id: 11032, event: "Encaminhada para a equipe", createdAt: timestamp },
        { id: 11033, event: "Orientação reutilizável registrada", createdAt: timestamp },
        { id: 11034, event: "Demanda resolvida e encerrada", createdAt: timestamp },
      ], createdAt: timestamp, updatedAt: timestamp,
    },
  ];

  const seedRequests = () => {
    const today = nowIso();
    return [
      {
        id: 4, title: "Acesso ao painel de indicadores", requesterName: "Rafael Costa", requesterSector: "Financeiro", targetSector: "Operações", category: "ops_access", desiredDate: dateInputWithOffset(4),
        description: "A equipe financeira precisa de acesso ao painel de indicadores para o fechamento mensal.",
        impact: "blocked", impactScore: 2, affectedPeople: "team", affectedScore: 1,
        urgency: "week", urgencyScore: 1, priorityScore: 4,
        calculatedPriority: "medium", criticalIncident: false, priority: "medium",
        status: "human_review", assignee: "Marina", attachments: [], guidance: null,
        history: [
          { id: 5, event: "Solicitação criada pelo setor Financeiro", createdAt: today },
          { id: 6, event: "Encaminhada para a equipe", createdAt: today },
        ], createdAt: today, updatedAt: today,
      },
      {
        id: 1, title: "Acesso ao sistema interno", requesterName: "Marina Alves", requesterSector: "Operações", targetSector: "Tecnologia", category: "tech_access", desiredDate: dateInputWithOffset(0),
        description: "Preciso de acesso ao sistema interno para a equipe.", impact: "blocked", impactScore: 2,
        affectedPeople: "team", affectedScore: 1, urgency: "today", urgencyScore: 3,
        priorityScore: 6,
        calculatedPriority: "high", criticalIncident: false, priority: "high",
        status: "human_review", assignee: "João", attachments: [], guidance: null,
        history: [
          { id: 1, event: "Solicitação criada", createdAt: today },
          { id: 2, event: "Encaminhada para a equipe", createdAt: today },
        ], createdAt: today, updatedAt: today,
      },
      {
        id: 2, title: "Cadastro de pessoa colaboradora", requesterName: "Ana Lima", requesterSector: "Pessoas", targetSector: "Operações", category: "ops_registration", desiredDate: dateInputWithOffset(6),
        description: "Cadastro de uma nova pessoa colaboradora.", impact: "impaired", impactScore: 1,
        affectedPeople: "team", affectedScore: 1, urgency: "week", urgencyScore: 1,
        priorityScore: 3, calculatedPriority: "medium", criticalIncident: false,
        priority: "medium", status: "open",
        assignee: null, attachments: [], guidance: null,
        history: [{ id: 3, event: "Solicitação criada", createdAt: today }], createdAt: today, updatedAt: today,
      },
      {
        id: 3, title: "Atualização de planilha compartilhada", requesterName: "Eli Souza", requesterSector: "Financeiro", targetSector: "Operações", category: "ops_spreadsheet", desiredDate: dateInputWithOffset(20),
        description: "Atualização de uma planilha compartilhada.", impact: "normal", impactScore: 0,
        affectedPeople: "self", affectedScore: 0, urgency: "wait", urgencyScore: 0,
        priorityScore: 0, calculatedPriority: "low", criticalIncident: false,
        priority: "low", status: "resolved",
        assignee: "Ana", attachments: [], guidance: null,
        history: [{ id: 4, event: "Solicitação criada", createdAt: today }], createdAt: today, updatedAt: today,
      },
      ...additionalReceivedDemoRequests(today),
    ];
  };

  const LocalStore = {
    read() {
      try {
        const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
        if (Array.isArray(saved)) {
          const migrated = saved.map((item) => refreshTimeSensitiveRequest({
            ...item,
            targetSector: item.targetSector || (item.requesterName === CURRENT_USER.name ? "Tecnologia" : "Operações"),
            desiredDate: item.desiredDate || todayInputValue(),
          })).map((item) => ({ ...item, category: migrateLegacyCategory(item) }));
          const demoKeys = new Set(migrated.map((item) => item.demoKey).filter(Boolean));
          const missingDemos = additionalReceivedDemoRequests().filter((item) => !demoKeys.has(item.demoKey));
          const withDemos = [...missingDemos, ...migrated];
          this.write(withDemos);
          return withDemos;
        }
      } catch (error) {
        console.warn("Pulse: não foi possível ler o armazenamento local.", error);
      }
      const seeded = seedRequests();
      this.write(seeded);
      return seeded;
    },
    write(items) { localStorage.setItem(STORAGE_KEY, JSON.stringify(items)); },
    async list() { return this.read(); },
    async create(payload, files = []) {
      const items = this.read();
      const timestamp = nowIso();
      const item = {
        id: Math.max(0, ...items.map((entry) => Number(entry.id))) + 1,
        ...payload,
        status: "open",
        assignee: null,
        guidance: null,
        attachments: files.map((file, index) => ({ id: Date.now() + index, name: file.name, size: file.size, mimeType: file.type })),
        history: [{ id: Date.now(), event: "Solicitação criada", createdAt: timestamp }],
        createdAt: timestamp,
        updatedAt: timestamp,
      };
      items.unshift(item);
      this.write(items);
      return item;
    },
    async patch(id, changes, event = "Solicitação atualizada") {
      const items = this.read();
      const index = items.findIndex((entry) => Number(entry.id) === Number(id));
      if (index < 0) throw new Error("Solicitação não encontrada");
      const timestamp = nowIso();
      items[index] = {
        ...items[index], ...changes, updatedAt: timestamp,
        history: [...(items[index].history || []), { id: Date.now(), event, createdAt: timestamp }],
      };
      this.write(items);
      return items[index];
    },
    async deleteAttachment(requestId, attachmentId) {
      const items = this.read();
      const index = items.findIndex((entry) => Number(entry.id) === Number(requestId));
      if (index < 0) throw new Error("Solicitação não encontrada");
      const attachment = (items[index].attachments || []).find((entry) => Number(entry.id) === Number(attachmentId));
      items[index].attachments = (items[index].attachments || []).filter((entry) => Number(entry.id) !== Number(attachmentId));
      items[index].updatedAt = nowIso();
      items[index].history = [...(items[index].history || []), {
        id: Date.now(), event: `Anexo removido: ${attachment?.name || "arquivo"}`, createdAt: items[index].updatedAt,
      }];
      this.write(items);
      return items[index];
    },
    async guidance(id, files = []) {
      const storedRequests = this.read();
      const item = storedRequests.find((entry) => Number(entry.id) === Number(id));
      if (!item) throw new Error("Solicitação não encontrada");
      const similarRequests = storedRequests.filter((entry) => (
        Number(entry.id) !== Number(id)
        && entry.status === "resolved"
        && entry.guidance?.body
      )).slice(0, 20).map((entry) => ({
        id: entry.id,
        title: entry.title,
        description: entry.description,
        targetSector: entry.targetSector,
        category: entry.category,
        status: entry.status,
        guidance: entry.guidance,
      }));
      let generatedGuidance = null;
      try {
        const interpretableAttachments = (await Promise.all(files.map(encodeFileForGuidance))).filter(Boolean);
        const response = await fetch("/api/guidance", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ...item, similarRequests, interpretableAttachments }),
        });
        if (response.ok) generatedGuidance = await response.json();
      } catch (_) { /* Mantém o fallback local quando o serviço estiver indisponível. */ }
      if (generatedGuidance?.found) {
        return this.patch(id, {
          status: "guidance_found",
          guidance: {
            title: generatedGuidance.title,
            body: generatedGuidance.body,
            source: generatedGuidance.source,
          },
        }, "Orientação contextual encontrada");
      }
      if (generatedGuidance && !generatedGuidance.found) {
        return this.patch(id, { status: "human_review" }, "Encaminhada para atendimento humano");
      }
      if (item.category === "access") {
        return this.patch(id, {
          status: "guidance_found",
          guidance: {
            title: "Como solicitar acesso a um sistema interno",
            body: "1. Identifique o sistema e o perfil de acesso necessário.\n2. Registre a justificativa e a aprovação da liderança.\n3. Encaminhe a solicitação para a equipe responsável.\n4. Aguarde a confirmação antes de compartilhar credenciais.",
            source: "Base demonstrativa do Pulse (fallback)",
          },
        }, "Orientação encontrada");
      }
      return this.patch(id, { status: "human_review" }, "Encaminhada para atendimento humano");
    },
  };

  const Api = {
    async request(path, options = {}) {
      const response = await fetch(`/api${path}`, {
        headers: options.body instanceof FormData ? {} : { "Content-Type": "application/json" },
        ...options,
      });
      if (!response.ok) {
        let message = `Erro ${response.status}`;
        try { message = (await response.json()).error || message; } catch (_) { /* noop */ }
        throw new Error(message);
      }
      if (response.status === 204) return null;
      return response.json();
    },
    async detect() {
      try {
        const response = await fetch("/api/health", { headers: { Accept: "application/json" } });
        const data = response.ok ? await response.json() : null;
        state.usingApi = data?.service === "pulse-api";
      } catch (_) { state.usingApi = false; }
      return state.usingApi;
    },
    async list() { return state.usingApi ? this.request("/requests") : LocalStore.list(); },
    async create(payload, files) {
      if (!state.usingApi) return LocalStore.create(payload, files);
      const item = await this.request("/requests", { method: "POST", body: JSON.stringify(payload) });
      for (const file of files) {
        const formData = new FormData();
        formData.append("file", file);
        await this.request(`/requests/${item.id}/attachments`, { method: "POST", body: formData });
      }
      return item;
    },
    async patch(id, changes, event) {
      if (!state.usingApi) return LocalStore.patch(id, changes, event);
      return this.request(`/requests/${id}`, { method: "PATCH", body: JSON.stringify({ ...changes, historyEvent: event }) });
    },
    async guidance(id, files = []) {
      return state.usingApi
        ? this.request(`/requests/${id}/guidance`, { method: "POST" })
        : LocalStore.guidance(id, files);
    },
    async resolve(id) {
      return state.usingApi
        ? this.request(`/requests/${id}/resolve`, { method: "POST" })
        : LocalStore.patch(id, { status: "resolved" }, "Demanda resolvida e encerrada");
    },
    async escalate(id) {
      return state.usingApi
        ? this.request(`/requests/${id}/escalate`, { method: "POST" })
        : LocalStore.patch(id, { status: "human_review" }, "Atendimento humano solicitado");
    },
    async deleteAttachment(requestId, attachmentId) {
      return state.usingApi
        ? this.request(`/requests/${requestId}/attachments/${attachmentId}`, { method: "DELETE" })
        : LocalStore.deleteAttachment(requestId, attachmentId);
    },
  };

  const badge = (type, value) => {
    const text = labels[type]?.[value] || value || "—";
    const tone = type === "priority" ? value : ({ resolved: "success", human_review: "warning", guidance_found: "info" }[value] || "");
    return `<span class="badge ${escapeHtml(tone)}">${escapeHtml(text)}</span>`;
  };

  const navItems = [
    ["dashboard", "home", "Início"], ["queue", "inbox", "Solicitações recebidas"],
    ["mine", "file", "Minhas solicitações"],
  ];

  function shell(content) {
    return `
      <div class="app-shell ${state.sidebarCollapsed ? "sidebar-collapsed" : ""}">
        ${state.mobileOpen ? '<button class="sidebar-overlay" data-action="close-menu" aria-label="Fechar menu"></button>' : ""}
        <aside id="navigation-panel" class="sidebar ${state.mobileOpen ? "open" : ""}" aria-label="Navegação principal">
          <button class="btn ghost icon-only sidebar-toggle" type="button" data-action="toggle-sidebar" aria-label="${state.sidebarCollapsed ? "Expandir menu" : "Recolher menu"}" aria-controls="navigation-panel" aria-expanded="${!state.sidebarCollapsed}" title="${state.sidebarCollapsed ? "Expandir menu" : "Recolher menu"}">${icon("menu")}</button>
          <a class="brand" href="#dashboard" aria-label="Pulse — página inicial">
            <span class="brand-mark">${icon("pulse")}</span>
            <span class="brand-copy"><strong>Pulse</strong></span>
          </a>
          <nav class="nav">
            <span class="nav-label">Operação</span>
            ${navItems.map(([route, iconName, label]) => `
              <a class="nav-link ${state.route === route ? "active" : ""}" href="#${route}" title="${label}" ${state.route === route ? 'aria-current="page"' : ""}>
                ${icon(iconName)}<span class="nav-text">${label}</span>
              </a>`).join("")}
          </nav>
          <div class="sidebar-footer">
            <div class="sidebar-footer-copy"><strong>Base demonstrativa</strong><br>Sem autenticação · preparada para LLM</div>
            <div class="zappts-signature" aria-label="Zappts">
              <span class="zappts-logo-frame"><img src="https://theagent.bz/vendors/api/media/file/patch-rx1147-precos-20261031T154913Z-zappts-8b43a0631d323d91.png?prefix=vendors%2Fsite" alt="" referrerpolicy="no-referrer"></span>
              <span class="zappts-wordmark">zappts</span>
            </div>
          </div>
        </aside>
        <div class="main-shell">
          <header class="topbar">
            <button class="btn ghost icon-only mobile-menu" data-action="open-menu" aria-label="Abrir menu" aria-controls="navigation-panel" aria-expanded="${state.mobileOpen}">${icon("menu")}</button>
            <div class="connection-status" title="${state.usingApi ? "Flask + SQLite" : "Persistência local do navegador"}">
              <span class="connection-dot ${state.usingApi ? "" : "local"}"></span>
              ${state.usingApi ? "API local conectada" : "Modo demonstração"}
            </div>
            <div class="user-summary" aria-label="Usuária demonstrativa: ${CURRENT_USER.name}, área ${CURRENT_USER.sector}">
              <span class="avatar">${CURRENT_USER.initials}</span>
              <span class="user-copy"><strong>${CURRENT_USER.name}</strong><small>${CURRENT_USER.sector}</small></span>
            </div>
          </header>
          <main id="main-content" class="page" tabindex="-1">${content}</main>
        </div>
      </div>
      ${humanConfirmationPopup()}`;
  }

  function toggleDesktopSidebar(button) {
    state.sidebarCollapsed = !state.sidebarCollapsed;
    const appShell = document.querySelector(".app-shell");
    appShell?.classList.toggle("sidebar-collapsed", state.sidebarCollapsed);
    const label = state.sidebarCollapsed ? "Expandir menu" : "Recolher menu";
    button.setAttribute("aria-label", label);
    button.setAttribute("aria-expanded", String(!state.sidebarCollapsed));
    button.setAttribute("title", label);
  }

  function humanConfirmationPopup() {
    if (!state.humanConfirmation) return "";
    return `<div class="confirmation-overlay">
      <section class="panel confirmation-dialog" role="dialog" aria-modal="true" aria-labelledby="human-confirmation-title" tabindex="-1">
        <span class="success-mark">${icon("check")}</span>
        <div><p class="eyebrow">Atendimento humano</p><h2 id="human-confirmation-title">Solicitação enviada</h2><p class="subtitle">A equipe responsável recebeu sua solicitação. Você pode acompanhar o andamento em Minhas solicitações.</p></div>
        <button class="btn" data-action="confirm-human-request">Ir para minhas solicitações</button>
      </section>
    </div>`;
  }

  function pageHeader(eyebrow, title, subtitle, action = "") {
    return `<header class="page-header"><div><p class="eyebrow">${eyebrow}</p><h1>${title}</h1><p class="subtitle">${subtitle}</p></div>${action}</header>`;
  }

  function requestRows(items, showDetailsAction = false, linkToHumanQueue = true, showTargetSector = false, highlightOverdue = false) {
    const personal = !linkToHumanQueue && !showDetailsAction;
    if (!items.length) return `<tr><td class="empty-table-cell" colspan="${showDetailsAction ? 8 : personal ? 7 : 6}">Nenhuma solicitação encontrada.</td></tr>`;
    return items.map((item) => {
      const isExpanded = Number(personal ? state.personalHistoryId : state.selectedId) === Number(item.id);
      const title = escapeHtml(item.title || labels.category[item.category]);
      const rowClasses = [
        highlightOverdue && isRequestOverdue(item) ? "request-overdue" : "",
        item.status === "resolved" ? "request-resolved" : "",
      ].filter(Boolean).join(" ");
      return `
      <tr class="${rowClasses}" ${personal ? `data-action="toggle-history" data-id="${item.id}"` : ""}>
        <td data-label="Data de envio">${formatDate(item.createdAt)}</td>
        <td data-label="Data desejada para resolução">${formatDesiredDate(item.desiredDate)}</td>
        <td data-label="Título">${showDetailsAction ? title : personal
          ? `<button type="button" class="table-link" aria-expanded="${isExpanded}"><span aria-hidden="true">${isExpanded ? "▾" : "▸"}</span> ${title}</button>`
          : `<button class="table-link" data-action="select-request" data-id="${item.id}">${title}</button>`}</td>
        <td data-label="Setor">${escapeHtml((showTargetSector || !linkToHumanQueue ? item.targetSector : item.requesterSector) || "—")}</td>
        ${showDetailsAction ? `<td data-label="Status">${badge("status", item.status)}</td>` : ""}
        <td data-label="Responsável">${escapeHtml(item.assignee || "—")}</td>
        <td data-label="Prioridade">${badge("priority", item.priority)}</td>
        ${personal ? `<td data-label="Status">${badge("status", item.status === "resolved" ? "resolved" : "human_review")}</td>` : ""}
        ${showDetailsAction ? `<td data-label="Ações"><button class="btn secondary small" data-action="toggle-request-details" data-id="${item.id}" aria-expanded="${isExpanded}">${icon(isExpanded ? "close" : "search")}${isExpanded ? "Ocultar" : "Detalhes"}</button></td>` : ""}
      </tr>
      ${personal && isExpanded ? `<tr class="inline-details-row"><td class="inline-details-cell" colspan="7">${historyMarkup(item)}</td></tr>` : ""}
      ${showDetailsAction && isExpanded ? `<tr class="inline-details-row"><td class="inline-details-cell" colspan="8">${detailsMarkup(item, true)}</td></tr>` : ""}`;
    }).join("");
  }

  function dashboardView() {
    const sectorRequests = state.requests.filter((item) => (
      normalizeSector(item.targetSector) === normalizeSector(CURRENT_USER.sector)
      && item.requesterName !== CURRENT_USER.name
    ));
    const receivedRequests = orderReceivedRequests(sectorRequests.filter((item) => wasReceivedByHumanTeam(item) && item.status !== "resolved"));
    const counts = {
      received: receivedRequests.length,
      progress: sectorRequests.filter(isRequestOverdue).length,
      waiting: sectorRequests.filter((item) => item.status === "open").length,
      resolved: sectorRequests.filter((item) => item.status === "resolved").length,
    };
    return `${pageHeader("Visão geral", `Olá, ${CURRENT_USER.name.split(" ")[0]}!`, "Acompanhe as solicitações recebidas pela equipe e o andamento da operação.", `<a class="btn" href="#new">${icon("plus")}Nova solicitação</a>`)}
      <section class="grid stats" aria-label="Indicadores da operação">
        ${[[counts.received,"Recebidas"],[counts.progress,"Atrasadas"],[counts.waiting,"Aguardando"],[counts.resolved,"Concluídas"]].map(([value,label]) => `<article class="panel stat"><strong class="stat-value">${value}</strong><span class="stat-label">${label}</span></article>`).join("")}
      </section>
      <div>
        <section class="panel" aria-labelledby="recent-title">
          <div class="panel-header"><div><h2 id="recent-title">Solicitações recebidas pendentes</h2><p class="subtitle">Demandas pendentes encaminhadas para análise e atendimento da equipe.</p></div></div>
          <div class="panel-body table-wrap"><table class="requests-table"><thead><tr><th>Data de envio</th><th>Data desejada para resolução</th><th>Título</th><th>Setor responsável</th><th>Responsável</th><th>Prioridade</th></tr></thead><tbody>${requestRows(receivedRequests.slice(0, 5), false, true, true, true)}</tbody></table></div>
        </section>
      </div>`;
  }

  function newRequestView() {
    return `${pageHeader("Nova solicitação", "Como podemos ajudar?", "Registre a demanda para consultar uma orientação ou encaminhá-la à equipe.")}
      <section class="panel form-panel" aria-labelledby="request-form-title">
        <div class="panel-header"><div><h2 id="request-form-title">Dados da solicitação</h2><p class="subtitle">Campos marcados com * são obrigatórios.</p></div></div>
        <form id="request-form" class="panel-body" novalidate>
          <div id="form-message" tabindex="-1"></div>
          <div class="form-grid">
            <div class="field"><label for="requesterName">Nome do solicitante</label><input class="input predefined" id="requesterName" name="requesterName" value="${CURRENT_USER.name}" readonly aria-readonly="true"><span class="field-help">Preenchido pelo perfil da pessoa.</span></div>
            <div class="field"><label for="requesterSector">Área</label><input class="input predefined" id="requesterSector" name="requesterSector" value="${CURRENT_USER.sector}" readonly aria-readonly="true"><span class="field-help">Preenchida pelo perfil da pessoa.</span></div>
            <div class="field"><label for="targetSector">Setor responsável <span class="required">*</span></label><select class="input" id="targetSector" name="targetSector" required><option value="">Selecione o setor de destino</option>${SECTORS.map((sector) => `<option value="${sector}">${sector}</option>`).join("")}</select></div>
            <div class="field"><label for="category">Categoria <span class="required">*</span></label><select class="input" id="category" name="category" required disabled><option value="">Selecione primeiro o setor responsável</option></select><span class="field-help">As categorias são definidas pelo setor de destino.</span></div>
            <div class="field full"><label for="desiredDate">Data desejada para resolução <span class="required">*</span></label><input class="input" id="desiredDate" name="desiredDate" type="date" min="${todayInputValue()}" required></div>
            <div class="field full"><label for="title">Título da solicitação <span class="required">*</span></label><input class="input" id="title" name="title" maxlength="120" placeholder="Resuma a solicitação em uma frase curta" required></div>
            <div class="field"><label for="impact">Impacto na atividade <span class="required">*</span></label><select class="input" id="impact" name="impact" required><option value="">Selecione</option><option value="normal">Atividade continua normalmente</option><option value="impaired">Atividade prejudicada</option><option value="blocked">Atividade bloqueada</option></select></div>
            <div class="field"><label for="affectedPeople">Pessoas afetadas <span class="required">*</span></label><select class="input" id="affectedPeople" name="affectedPeople" required><option value="">Selecione</option><option value="self">Somente eu</option><option value="team">Minha equipe</option><option value="multiple">Várias equipes</option></select></div>
            <div class="field priority-row-field"><label for="urgency">Urgência automática</label><select class="input predefined" id="urgency" name="urgency" disabled aria-describedby="urgency-help"><option value="wait">Pode aguardar</option><option value="week">Precisa ser resolvido nesta semana</option><option value="today">Precisa ser resolvido hoje</option></select><span class="field-help" id="urgency-help">Calculada a partir da data desejada para resolução.</span></div>
            <div class="field priority-row-field"><label for="priority">Prioridade calculada</label><select class="input predefined" id="priority" name="priority" disabled aria-describedby="priority-help"><option value="low">Baixa</option><option value="medium">Média</option><option value="high">Alta</option></select><span class="field-help" id="priority-help">Calculada pelo sistema a partir dos critérios.</span></div>
            <div class="field full"><label class="button-row" for="criticalIncident"><input id="criticalIncident" name="criticalIncident" type="checkbox"> Incidente crítico confirmado</label></div>
            <div class="field full"><label for="description">Descrição da solicitação <span class="required">*</span></label><textarea class="input" id="description" name="description" maxlength="500" placeholder="Conte o que você precisa, incluindo contexto e resultado esperado." required></textarea><div class="field-help"><span>Não inclua senhas ou dados sensíveis.</span><span id="description-count">0 / 500</span></div></div>
            <div class="field full"><span id="attachment-label">Anexos</span><label class="upload-zone" for="attachments" tabindex="0">${icon("upload")}<strong>Adicionar arquivos</strong><span class="subtitle">TXT, CSV e Excel de até 2 MB podem ser interpretados pela IA. Imagens e outros formatos ficam somente como anexos. Limite geral: 10 MB.</span><input id="attachments" name="attachments" type="file" multiple aria-labelledby="attachment-label"></label><div id="file-list" class="file-list"></div></div>
          </div>
          <div class="form-actions"><a class="btn ghost" href="#dashboard">Cancelar</a><button class="btn" type="submit">${icon("search")}<span>Avançar</span></button></div>
        </form>
      </section>`;
  }

  function mineView() {
    const myRequests = state.requests.filter((item) => item.requesterName === CURRENT_USER.name);
    return `${pageHeader("Acompanhamento", "Minhas solicitações", "Consulte o status das solicitações feitas por você.", `<a class="btn" href="#new">${icon("plus")}Nova solicitação</a>`)}
      <section class="panel"><div class="panel-header"><h2>Solicitações feitas por mim</h2></div><div class="panel-body table-wrap"><table class="requests-table personal-table"><thead><tr><th>Data de envio</th><th>Data desejada para resolução</th><th>Título</th><th>Setor responsável</th><th>Responsável</th><th>Prioridade</th><th>Status</th></tr></thead><tbody>${requestRows(myRequests, false, false)}</tbody></table></div></section>`;
  }

  function historyMarkup(item) {
    const events = item.history || [];
    return `<article class="panel detail-card"><h3>Histórico</h3>${events.length
      ? `<ol class="timeline">${events.map(entry => `<li>${escapeHtml(entry.event)}<time datetime="${escapeHtml(entry.createdAt)}">${formatDate(entry.createdAt, true)}</time></li>`).join("")}</ol>`
      : "<p>Ainda não há eventos registrados.</p>"}</article>`;
  }

  function selectedRequest() {
    return state.requests.find((item) => Number(item.id) === Number(state.selectedId)) || state.requests[0];
  }

  function detailsMarkup(item, allowPriorityReview = false) {
    if (!item) return `<div class="empty-state"><div><span class="empty-icon">${icon("inbox")}</span><h2>Nenhuma solicitação</h2><p class="subtitle">As solicitações encaminhadas para a equipe aparecerão aqui.</p></div></div>`;
    const attachments = item.attachments?.length
      ? item.attachments.map((attachment) => `<div class="file-item"><span>${icon("paperclip")} ${escapeHtml(attachment.name)} <span class="file-size">${Math.ceil((attachment.size || 0) / 1024)} KB · ${escapeHtml(attachmentPurpose(attachment))}</span></span><button class="btn ghost small" type="button" data-action="delete-attachment" data-request-id="${item.id}" data-attachment-id="${attachment.id}" aria-label="Excluir o arquivo ${escapeHtml(attachment.name)}">${icon("close")}Excluir</button></div>`).join("")
      : `<p class="subtitle">Nenhum anexo nesta solicitação.</p>`;
    const statusAction = item.status === "resolved"
      ? `<button class="btn secondary" data-action="reopen" data-id="${item.id}">${icon("arrow")}Marcar como não concluída</button>`
      : `<button class="btn" data-action="resolve" data-id="${item.id}">${icon("check")}Marcar como concluída</button>`;
    const hideDetailsAction = `<button class="btn ghost" data-action="toggle-request-details" data-id="${item.id}">${icon("close")}Ocultar</button>`;
    const detailGroups = [
      [
        ["Título", escapeHtml(item.title || "—")],
        ["Solicitante", escapeHtml(item.requesterName)],
        ["Data de envio", formatDate(item.createdAt, true)],
        ["Área solicitante", escapeHtml(item.requesterSector)],
      ],
      [
        ["Data desejada para resolução", formatDesiredDate(item.desiredDate)],
        ["Setor responsável", escapeHtml(item.targetSector || "—")],
        ["Categoria", escapeHtml(labels.category[item.category] || item.category)],
      ],
      [
        ["Prioridade calculada", badge("priority", item.calculatedPriority || item.priority)],
        ["Prioridade atual", badge("priority", item.priority)],
        ["Status", badge("status", item.status)],
      ],
    ];
    const detailGroupMarkup = (group) => `<div class="detail-group">${group.map(([label, value]) => `<div class="detail-item${label === "Título" ? " detail-item-title" : ""}"><span class="detail-label">${label}</span><span class="detail-value">${value}</span></div>`).join("")}</div>`;
    return `<div class="grid details-grid">
      <article class="panel detail-card"><h3>Detalhes da solicitação</h3><div class="detail-list">${detailGroupMarkup(detailGroups[0])}${detailGroupMarkup(detailGroups[1])}<div class="detail-item detail-item-full"><span class="detail-label">Descrição</span><span class="detail-value">${escapeHtml(item.description)}</span></div>${detailGroupMarkup(detailGroups[2])}</div><h3>Anexos</h3><div class="file-list">${attachments}</div>${allowPriorityReview ? `<div class="field priority-review-field"><label for="priority-review-${item.id}">Revisar prioridade</label><div class="priority-review-row"><select class="input" id="priority-review-${item.id}" data-priority-review><option value="low" ${item.priority === "low" ? "selected" : ""}>Baixa</option><option value="medium" ${item.priority === "medium" ? "selected" : ""}>Média</option><option value="high" ${item.priority === "high" ? "selected" : ""}>Alta</option></select><button class="btn secondary" data-action="review-priority" data-id="${item.id}">Salvar prioridade revisada</button></div><div class="button-row status-action-row">${statusAction}${hideDetailsAction}</div></div>` : ""}</article>
      ${historyMarkup(item)}
    </div>`;
  }

  function queueView() {
    const queue = orderReceivedRequests(state.requests.filter(isReceivedByCurrentSector));
    const filtered = queue.filter((item) => (state.filters.priority === "all" || item.priority === state.filters.priority) && (state.filters.status === "all" || item.status === state.filters.status));
    return `${pageHeader("Operação humana", "Atendimento humano", "Fila de solicitações que precisam de análise da equipe.")}
      <section class="panel">
        <div class="panel-header"><div><h2>Fila de atendimento</h2><p class="subtitle">Selecione um item para consultar detalhes e histórico.</p></div><div class="filters"><label><span class="sr-only">Filtrar prioridade</span><select class="input" data-filter="priority"><option value="all">Todas as prioridades</option>${Object.entries(labels.priority).map(([v,l]) => `<option value="${v}" ${state.filters.priority===v?"selected":""}>${l}</option>`).join("")}</select></label><label><span class="sr-only">Filtrar status</span><select class="input" data-filter="status"><option value="all">Todos os status</option><option value="human_review" ${state.filters.status==="human_review"?"selected":""}>Pendente</option><option value="resolved" ${state.filters.status==="resolved"?"selected":""}>Concluída</option></select></label></div></div>
        <div class="panel-body table-wrap"><table class="requests-table with-actions"><thead><tr><th>Data de envio</th><th>Data desejada para resolução</th><th>Título</th><th>Setor responsável</th><th>Status</th><th>Responsável</th><th>Prioridade</th><th>Ações</th></tr></thead><tbody>${requestRows(filtered, true, true, true)}</tbody></table></div>
      </section>`;
  }

  function guidanceView() {
    const item = selectedRequest();
    if (!item?.guidance) {
      return `${pageHeader("Orientação", "Nenhuma orientação selecionada", "Crie uma solicitação de acesso para experimentar o fluxo demonstrativo.")}
        <section class="panel empty-state"><div><span class="empty-icon">${icon("spark")}</span><h2>Comece por uma solicitação</h2><p class="subtitle">A orientação encontrada será exibida aqui com sua fonte e ações de continuidade.</p><a class="btn" href="#new" style="margin-top:18px">${icon("plus")}Nova solicitação</a></div></section>`;
    }
    return `${pageHeader("Reaproveitamento de conhecimento", "Orientação encontrada", "Encontramos uma orientação que pode resolver sua demanda.")}
      <section class="panel guidance-card">
        <div class="guidance-heading"><span class="success-mark">${icon("check")}</span><div><h2>${escapeHtml(item.guidance.title)}</h2><p class="subtitle">Revise a orientação antes de confirmar.</p></div></div>
        <div class="guidance-content"><p class="guidance-body">${escapeHtml(item.guidance.body)}</p><div class="source-line">${icon("file")}<span>Fonte: ${escapeHtml(item.guidance.source)}</span></div></div>
        <div class="guidance-actions"><button class="btn" data-action="resolve" data-id="${item.id}">${icon("check")}Resolveu minha demanda</button><button class="btn secondary" data-action="escalate" data-id="${item.id}">${icon("people")}Preciso de atendimento</button></div>
      </section>`;
  }

  function loadingView() {
    return `${pageHeader("Carregando", "Preparando o Pulse…", "Estamos recuperando as solicitações.")}<div class="panel panel-body skeleton-grid" aria-label="Carregando conteúdo"><div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div></div>`;
  }

  function errorView() {
    return `${pageHeader("Não foi possível carregar", "Algo não saiu como esperado", state.error)}<section class="panel empty-state"><div><span class="empty-icon">${icon("alert")}</span><h2>Tente novamente</h2><p class="subtitle">Se o problema continuar, confirme se o backend Flask está em execução.</p><button class="btn" data-action="retry" style="margin-top:18px">Tentar novamente</button></div></section>`;
  }

  function render() {
    let content;
    if (state.loading) content = loadingView();
    else if (state.error) content = errorView();
    else content = ({ dashboard: dashboardView, new: newRequestView, mine: mineView, queue: queueView, guidance: guidanceView }[state.route] || dashboardView)();
    document.getElementById("app").innerHTML = shell(content);
    document.getElementById("app").setAttribute("aria-busy", String(state.loading));
    bindPageEvents();
    document.querySelector(".confirmation-dialog")?.focus();
  }

  function toast(message, tone = "success") {
    const region = document.getElementById("toast-region");
    const element = document.createElement("div");
    element.className = "toast";
    element.innerHTML = `${icon(tone === "error" ? "alert" : "check")}<span>${escapeHtml(message)}</span>`;
    region.appendChild(element);
    window.setTimeout(() => element.remove(), 4200);
  }

  async function loadRequests() {
    state.loading = true;
    state.error = "";
    render();
    try {
      await Api.detect();
      state.requests = await Api.list();
    } catch (error) {
      state.error = error.message || "Falha ao carregar as solicitações.";
    } finally {
      state.loading = false;
      render();
    }
  }

  function navigate(route) {
    const normalized = routes.has(route) ? route : "dashboard";
    if (state.route === "new" && normalized !== "new") state.pendingFiles = [];
    state.route = normalized;
    state.mobileOpen = false;
    render();
    if (normalized === "mine") refreshPersonalList().catch(() => {});
  }

  function bindPageEvents() {
    const description = document.getElementById("description");
    if (description) description.addEventListener("input", () => {
      document.getElementById("description-count").textContent = `${description.value.length} / 500`;
    });
    const input = document.getElementById("attachments");
    if (input) input.addEventListener("change", () => {
      state.pendingFiles = Array.from(input.files || []);
      renderFiles();
    });
    const upload = document.querySelector(".upload-zone");
    if (upload) {
      upload.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); input.click(); }
      });
      ["dragenter", "dragover"].forEach((name) => upload.addEventListener(name, (event) => { event.preventDefault(); upload.classList.add("drag"); }));
      ["dragleave", "drop"].forEach((name) => upload.addEventListener(name, (event) => { event.preventDefault(); upload.classList.remove("drag"); }));
    }
    const targetSector = document.getElementById("targetSector");
    if (targetSector) targetSector.addEventListener("change", updateCategoryOptions);
    document.getElementById("request-form")?.addEventListener("submit", submitRequest);
    document.querySelectorAll("#request-form [required]").forEach((field) => {
      const clearMissingState = () => {
        if (!String(field.value || "").trim()) return;
        field.classList.remove("input-missing");
        field.removeAttribute("aria-invalid");
        field.closest(".field")?.classList.remove("field-missing");
      };
      field.addEventListener("input", clearMissingState);
      field.addEventListener("change", clearMissingState);
    });
    const priorityInputs = ["impact", "affectedPeople", "desiredDate", "criticalIncident"]
      .map((id) => document.getElementById(id))
      .filter(Boolean);
    priorityInputs.forEach((element) => element.addEventListener("change", updatePriorityPreview));
    updatePriorityPreview();
    document.querySelectorAll("[data-filter]").forEach((select) => select.addEventListener("change", () => {
      state.filters[select.dataset.filter] = select.value; render();
    }));
  }

  function updateCategoryOptions() {
    const targetSector = document.getElementById("targetSector");
    const category = document.getElementById("category");
    if (!targetSector || !category) return;
    const options = CATEGORIES_BY_SECTOR[targetSector.value] || [];
    const previousValue = category.value;
    category.disabled = options.length === 0;
    category.innerHTML = options.length
      ? `<option value="">Selecione</option>${options.map(([value, label]) => `<option value="${value}">${label}</option>`).join("")}`
      : '<option value="">Selecione primeiro o setor responsável</option>';
    if (options.some(([value]) => value === previousValue)) category.value = previousValue;
    category.classList.remove("input-missing");
    category.removeAttribute("aria-invalid");
    category.closest(".field")?.classList.remove("field-missing");
  }

  function readPriorityValues() {
    return {
      impact: document.getElementById("impact")?.value || "",
      affectedPeople: document.getElementById("affectedPeople")?.value || "",
      urgency: document.getElementById("urgency")?.value || "",
      criticalIncident: Boolean(document.getElementById("criticalIncident")?.checked),
    };
  }

  function updatePriorityPreview() {
    const desiredDate = document.getElementById("desiredDate");
    const urgency = document.getElementById("urgency");
    const priority = document.getElementById("priority");
    if (!priority) return;
    urgency.value = urgencyFromDesiredDate(desiredDate?.value);
    priority.value = calculatePriority(readPriorityValues()).calculatedPriority;
  }

  function renderFiles() {
    const list = document.getElementById("file-list");
    if (!list) return;
    list.innerHTML = state.pendingFiles.map((file, index) => `<div class="file-item"><span>${icon("paperclip")} ${escapeHtml(file.name)} <span class="file-size">${Math.ceil(file.size / 1024)} KB · ${escapeHtml(attachmentPurpose(file))}</span></span><button class="btn ghost small" type="button" data-action="remove-pending-file" data-index="${index}" aria-label="Remover o arquivo ${escapeHtml(file.name)}">${icon("close")}Remover</button></div>`).join("");
  }

  function highlightMissingRequiredFields(form) {
    const requiredFields = Array.from(form.querySelectorAll("[required]"));
    const missingFields = requiredFields.filter((field) => !String(field.value || "").trim());
    requiredFields.forEach((field) => {
      const isMissing = missingFields.includes(field);
      field.classList.toggle("input-missing", isMissing);
      field.closest(".field")?.classList.toggle("field-missing", isMissing);
      if (isMissing) field.setAttribute("aria-invalid", "true");
      else field.removeAttribute("aria-invalid");
    });
    missingFields[0]?.focus();
    return missingFields;
  }

  async function submitRequest(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const message = document.getElementById("form-message");
    const submit = form.querySelector('[type="submit"]');
    const data = new FormData(form);
    const priorityValues = {
      impact: String(data.get("impact") || ""),
      affectedPeople: String(data.get("affectedPeople") || ""),
      urgency: String(data.get("urgency") || ""),
      criticalIncident: data.get("criticalIncident") === "on",
    };
    const priorityResult = calculatePriority(priorityValues);
    const payload = {
      requesterName: String(data.get("requesterName") || "").trim(), requesterSector: String(data.get("requesterSector") || "").trim(),
      targetSector: String(data.get("targetSector") || "").trim(),
      category: String(data.get("category") || "").trim(),
      desiredDate: String(data.get("desiredDate") || "").trim(),
      title: String(data.get("title") || "").trim(),
      description: String(data.get("description") || "").trim(),
      ...priorityValues,
      ...priorityResult,
      priority: priorityResult.calculatedPriority,
    };
    const missingFields = highlightMissingRequiredFields(form);
    if (missingFields.length) {
      message.innerHTML = `<div class="notice error" role="alert" style="margin-bottom:18px">${icon("alert")}<span>Preencha os campos obrigatórios destacados em vermelho.</span></div>`;
      return;
    }
    const files = [...state.pendingFiles];
    if (files.some((file) => file.size > 10 * 1024 * 1024)) {
      message.innerHTML = `<div class="notice error" style="margin-bottom:18px">${icon("alert")}<span>Cada arquivo deve ter no máximo 10 MB.</span></div>`;
      message.focus();
      return;
    }
    submit.disabled = true;
    submit.innerHTML = `<span class="spinner"></span><span>Consultando…</span>`;
    try {
      const created = await Api.create(payload, files);
      const guided = await Api.guidance(created.id, files);
      state.requests = await Api.list();
      state.selectedId = guided.id;
      if (guided.status === "guidance_found") {
        location.hash = "guidance";
        toast("Orientação encontrada com sucesso.");
      } else {
        state.humanConfirmation = guided.id;
        render();
      }
    } catch (error) {
      submit.disabled = false;
      submit.innerHTML = `${icon("search")}<span>Avançar</span>`;
      message.innerHTML = `<div class="notice error" style="margin-bottom:18px">${icon("alert")}<span>${escapeHtml(error.message)}</span></div>`;
      message.focus();
    }
  }

  document.addEventListener("click", async (event) => {
    const target = event.target.closest("[data-action]");
    if (!target) return;
    const action = target.dataset.action;
    if (action === "toggle-history") {
      const id = Number(target.dataset.id);
      state.personalHistoryId = state.personalHistoryId === id ? null : id;
      const body = target.closest("tbody");
      body.innerHTML = requestRows(state.requests.filter(item => item.requesterName === CURRENT_USER.name), false, false);
      body.querySelector(`[data-id="${id}"] button`)?.focus({ preventScroll: true });
    }
    if (action === "open-menu") { state.mobileOpen = true; render(); }
    if (action === "close-menu") { state.mobileOpen = false; render(); }
    if (action === "toggle-sidebar") toggleDesktopSidebar(target);
    if (action === "retry") loadRequests();
    if (action === "confirm-human-request") {
      state.humanConfirmation = null;
      location.hash = "mine";
      if (state.route === "mine") render();
      toast("Solicitação disponível em Minhas solicitações.");
    }
    if (action === "select-request") { state.selectedId = Number(target.dataset.id); location.hash = "queue"; if (state.route === "queue") render(); }
    if (action === "toggle-request-details") {
      const id = Number(target.dataset.id);
      state.selectedId = Number(state.selectedId) === id ? null : id;
      render();
    }
    if (action === "remove-pending-file") {
      state.pendingFiles.splice(Number(target.dataset.index), 1);
      renderFiles();
    }
    if (action === "delete-attachment") {
      target.disabled = true;
      try {
        await Api.deleteAttachment(Number(target.dataset.requestId), Number(target.dataset.attachmentId));
        state.requests = await Api.list();
        render();
        toast("Anexo excluído com sucesso.");
      } catch (error) {
        target.disabled = false;
        toast(error.message, "error");
      }
    }
    if (action === "review-priority") {
      const id = Number(target.dataset.id);
      const priority = document.querySelector("[data-priority-review]").value;
      await Api.patch(id, { priority, priorityReviewed: true }, `Prioridade revisada pela equipe para ${labels.priority[priority]}`);
      state.requests = await Api.list();
      render();
      toast("Prioridade revisada com sucesso.");
    }
    if (action === "reopen") {
      target.disabled = true;
      try {
        const id = Number(target.dataset.id);
        await Api.patch(id, { status: "human_review" }, "Solicitação marcada como não concluída");
        state.requests = await Api.list();
        render();
        toast("Solicitação marcada como não concluída.");
      } catch (error) { target.disabled = false; toast(error.message, "error"); }
    }
    if (action === "resolve" || action === "escalate") {
      target.disabled = true;
      try {
        const id = Number(target.dataset.id);
        const resolvedFromHumanQueue = action === "resolve" && state.route === "queue";
        await (action === "resolve" ? Api.resolve(id) : Api.escalate(id));
        state.requests = await Api.list();
        if (action === "escalate") {
          state.humanConfirmation = id;
          render();
        } else if (resolvedFromHumanQueue) {
          state.selectedId = null;
          render();
          toast("Solicitação marcada como concluída.");
        } else {
          location.hash = "mine";
          toast("Demanda encerrada com sucesso.");
        }
      } catch (error) { target.disabled = false; toast(error.message, "error"); }
    }
  });

  window.addEventListener("hashchange", () => navigate(location.hash.slice(1)));

  async function init() {
    state.route = routes.has(location.hash.slice(1)) ? location.hash.slice(1) : "dashboard";
    await loadRequests();
  }

  async function refreshAgingPriorities() {
    if (state.loading || state.error || state.route === "new" || state.humanConfirmation) return;
    state.requests = await Api.list();
    render();
  }

  window.setInterval(() => refreshAgingPriorities().catch(() => {}), 15 * 60 * 1000);
  async function refreshPersonalList() {
    const body = document.querySelector(".personal-table tbody");
    if (!body || document.hidden) return;
    const items = await Api.list();
    if (!body.isConnected) return;
    state.requests = items;
    const rows = requestRows(items.filter(item => item.requesterName === CURRENT_USER.name), false, false);
    if (body.innerHTML !== rows) body.innerHTML = rows;
  }
  window.addEventListener("storage", event => {
    if (!state.usingApi && event.key === STORAGE_KEY) refreshPersonalList().catch(() => {});
  });
  window.setInterval(() => {
    if (state.usingApi && state.route === "mine") refreshPersonalList().catch(() => {});
  }, 15000);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") refreshAgingPriorities().catch(() => {});
  });

  init();
})();
