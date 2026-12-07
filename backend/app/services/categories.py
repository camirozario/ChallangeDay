"""Sector-specific request categories shared by validation and guidance."""

CATEGORIES_BY_SECTOR = {
    "Operações": {
        "ops_access": "Acessos a painéis e relatórios",
        "ops_registration": "Cadastros operacionais",
        "ops_spreadsheet": "Planilhas e integrações",
        "ops_process": "Processos operacionais",
        "ops_other": "Outras solicitações",
    },
    "Financeiro": {
        "fin_payment": "Pagamentos e contas",
        "fin_reimbursement": "Reembolsos",
        "fin_invoice": "Notas fiscais",
        "fin_cost_center": "Centro de custo",
        "fin_other": "Outras solicitações",
    },
    "Pessoas": {
        "people_vacation": "Férias",
        "people_benefits": "Benefícios",
        "people_payroll": "Folha de pagamento e holerite",
        "people_registration": "Cadastro de pessoa colaboradora",
        "people_other": "Outras solicitações",
    },
    "Tecnologia": {
        "tech_access": "Acessos e permissões",
        "tech_incident": "Incidentes e indisponibilidade",
        "tech_system": "Sistemas e integrações",
        "tech_equipment": "Equipamentos",
        "tech_other": "Outras solicitações",
    },
    "Jurídico": {
        "legal_contract": "Contratos",
        "legal_review": "Análise jurídica",
        "legal_privacy": "Privacidade e proteção de dados",
        "legal_other": "Outras solicitações",
    },
    "Comercial": {
        "sales_crm": "CRM e cadastro comercial",
        "sales_proposal": "Propostas e contratos comerciais",
        "sales_report": "Relatórios e indicadores",
        "sales_other": "Outras solicitações",
    },
}

CATEGORY_LABELS = {
    category: label
    for categories in CATEGORIES_BY_SECTOR.values()
    for category, label in categories.items()
}

LEGACY_CATEGORIES = {
    "Operações": {
        "access": "ops_access",
        "registration": "ops_registration",
        "spreadsheet": "ops_spreadsheet",
        "other": "ops_other",
    },
    "Tecnologia": {
        "access": "tech_access",
        "registration": "tech_other",
        "spreadsheet": "tech_system",
        "other": "tech_other",
    },
    "Financeiro": {"finance": "fin_payment", "other": "fin_other"},
    "Pessoas": {"people": "people_other", "other": "people_other"},
    "Jurídico": {"other": "legal_other"},
    "Comercial": {"other": "sales_other"},
}


def normalize_category(sector, category):
    return LEGACY_CATEGORIES.get(sector, {}).get(category, category)


def is_valid_category(sector, category):
    return category in CATEGORIES_BY_SECTOR.get(sector, {})
