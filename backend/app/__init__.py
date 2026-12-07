import os
from pathlib import Path

from flask import Flask, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
from sqlalchemy import inspect, text

from .extensions import db
from .models import Request, RequestEvent
from .routes import api


BASE_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BASE_DIR.parent
FRONTEND_DIR = PROJECT_DIR / "frontend"
load_dotenv(BASE_DIR / ".env")


def create_app(test_config=None):
    app = Flask(__name__, static_folder=None)
    instance_dir = BASE_DIR / "instance"
    upload_dir = BASE_DIR / "uploads"
    instance_dir.mkdir(exist_ok=True)
    upload_dir.mkdir(exist_ok=True)

    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.getenv(
            "DATABASE_URL", f"sqlite:///{instance_dir / 'pulse.db'}"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,
        UPLOAD_FOLDER=str(upload_dir),
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": ["http://localhost:*", "http://127.0.0.1:*"]}})
    app.register_blueprint(api)

    with app.app_context():
        db.create_all()
        ensure_request_columns()
        seed_database()

    @app.get("/")
    def frontend_index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<path:path>")
    def frontend_assets(path):
        candidate = FRONTEND_DIR / path
        if candidate.is_file():
            return send_from_directory(FRONTEND_DIR, path)
        return send_from_directory(FRONTEND_DIR, "index.html")

    return app


def ensure_request_columns():
    if db.engine.dialect.name != "sqlite":
        return
    existing = {column["name"] for column in inspect(db.engine).get_columns("requests")}
    target_sector_added = "target_sector" not in existing
    columns = {
        "title": "VARCHAR(180) NOT NULL DEFAULT 'Solicitação'",
        "desired_date": "DATE",
        "target_sector": "VARCHAR(120) NOT NULL DEFAULT 'Operações'",
        "impact": "VARCHAR(20)",
        "impact_score": "INTEGER NOT NULL DEFAULT 0",
        "affected_people": "VARCHAR(20)",
        "affected_score": "INTEGER NOT NULL DEFAULT 0",
        "urgency": "VARCHAR(20)",
        "urgency_score": "INTEGER NOT NULL DEFAULT 0",
        "priority_score": "INTEGER NOT NULL DEFAULT 0",
        "calculated_priority": "VARCHAR(20) NOT NULL DEFAULT 'low'",
        "critical_incident": "BOOLEAN NOT NULL DEFAULT 0",
        "priority_reviewed": "BOOLEAN NOT NULL DEFAULT 0",
    }
    for name, definition in columns.items():
        if name not in existing:
            db.session.execute(text(f"ALTER TABLE requests ADD COLUMN {name} {definition}"))
    db.session.execute(
        text("UPDATE requests SET calculated_priority = priority WHERE impact IS NULL")
    )
    db.session.execute(
        text("UPDATE requests SET desired_date = COALESCE(date(created_at, '+5 day'), date('now', '+5 day')) WHERE desired_date IS NULL")
    )
    if target_sector_added:
        db.session.execute(
            text("UPDATE requests SET target_sector = 'Tecnologia' WHERE requester_name = 'Marina Alves'")
        )
    db.session.execute(
        text(
            """
            UPDATE requests
            SET title = CASE
                WHEN requester_name = 'Rafael Costa' THEN 'Acesso ao painel de indicadores'
                WHEN category = 'access' THEN 'Acesso ao sistema interno'
                WHEN category = 'registration' THEN 'Cadastro de pessoa colaboradora'
                WHEN category = 'spreadsheet' THEN 'Atualização de planilha compartilhada'
                ELSE 'Solicitação'
            END
            WHERE title IS NULL OR title = 'Solicitação'
            """
        )
    )
    db.session.execute(
        text(
            """
            UPDATE requests
            SET category = CASE
                WHEN target_sector = 'Operações' AND category = 'access' THEN 'ops_access'
                WHEN target_sector = 'Operações' AND category = 'registration' THEN 'ops_registration'
                WHEN target_sector = 'Operações' AND category = 'spreadsheet' THEN 'ops_spreadsheet'
                WHEN target_sector = 'Tecnologia' AND category = 'access' THEN 'tech_access'
                ELSE category
            END
            """
        )
    )
    db.session.commit()


def build_received_demo_request():
    return Request(
        requester_name="Rafael Costa",
        requester_sector="Financeiro",
        target_sector="Operações",
        category="ops_access",
        title="Acesso ao painel de indicadores",
        description=(
            "A equipe financeira precisa de acesso ao painel de indicadores "
            "para o fechamento mensal."
        ),
        impact="blocked",
        impact_score=2,
        affected_people="team",
        affected_score=1,
        urgency="week",
        urgency_score=1,
        priority_score=4,
        calculated_priority="medium",
        priority="medium",
        status="human_review",
        assignee="Marina",
    )


def build_additional_received_demo_requests():
    return [
        Request(
            requester_name="Beatriz Lima",
            requester_sector="Pessoas",
            target_sector="Operações",
            category="ops_access",
            title="Ajuste de permissão no relatório",
            description="Precisamos liberar o relatório operacional para a liderança de Pessoas.",
            impact="blocked",
            impact_score=2,
            affected_people="team",
            affected_score=1,
            urgency="today",
            urgency_score=3,
            priority_score=6,
            calculated_priority="high",
            priority="high",
            status="human_review",
            assignee="Marina",
        ),
        Request(
            requester_name="Carlos Mendes",
            requester_sector="Financeiro",
            target_sector="Operações",
            category="ops_registration",
            title="Revisão de cadastro de fornecedor",
            description="O cadastro do novo fornecedor precisa ser revisado antes do próximo pagamento.",
            impact="impaired",
            impact_score=1,
            affected_people="team",
            affected_score=1,
            urgency="week",
            urgency_score=1,
            priority_score=3,
            calculated_priority="medium",
            priority="medium",
            status="human_review",
            assignee="Marina",
        ),
        Request(
            requester_name="Juliana Rocha",
            requester_sector="Comercial",
            target_sector="Operações",
            category="ops_spreadsheet",
            title="Correção de integração da planilha",
            description="A planilha comercial deixou de atualizar os dados no painel operacional.",
            impact="impaired",
            impact_score=1,
            affected_people="multiple",
            affected_score=2,
            urgency="week",
            urgency_score=1,
            priority_score=4,
            calculated_priority="medium",
            priority="medium",
            status="resolved",
            assignee="Marina",
        ),
        Request(
            requester_name="Lucas Nunes",
            requester_sector="Comercial",
            target_sector="Operações",
            category="ops_access",
            title="Acesso somente leitura ao painel comercial",
            description=(
                "A liderança comercial precisava consultar indicadores do painel "
                "sem permissão para editar dados."
            ),
            impact="impaired",
            impact_score=1,
            affected_people="team",
            affected_score=1,
            urgency="today",
            urgency_score=3,
            priority_score=5,
            calculated_priority="high",
            priority="high",
            status="resolved",
            assignee="Marina",
            guidance_title="Solicitação de perfil somente leitura",
            guidance_body=(
                "1. Confirmar qual painel e quais indicadores precisam ser consultados.\n"
                "2. Registrar que o perfil solicitado deve permitir somente leitura e "
                "informar a finalidade do acesso.\n"
                "3. Encaminhar a validação ao responsável pelo painel sem compartilhar "
                "credenciais."
            ),
            guidance_source="Solicitação simulada resolvida #1101",
        ),
        Request(
            requester_name="Fernanda Alves",
            requester_sector="Financeiro",
            target_sector="Operações",
            category="ops_registration",
            title="Duplicidade no cadastro de fornecedor",
            description=(
                "O mesmo fornecedor aparecia duas vezes na base, com razão social "
                "semelhante e o mesmo CNPJ."
            ),
            impact="impaired",
            impact_score=1,
            affected_people="team",
            affected_score=1,
            urgency="today",
            urgency_score=3,
            priority_score=5,
            calculated_priority="high",
            priority="high",
            status="resolved",
            assignee="Marina",
            guidance_title="Conferência de cadastro duplicado",
            guidance_body=(
                "1. Comparar o CNPJ e a razão social dos dois registros.\n"
                "2. Preservar o cadastro já utilizado quando os identificadores "
                "representarem a mesma empresa.\n"
                "3. Encaminhar divergências de dados ao Financeiro antes de alterar ou "
                "remover um registro."
            ),
            guidance_source="Solicitação simulada resolvida #1102",
        ),
        Request(
            requester_name="Paula Martins",
            requester_sector="Comercial",
            target_sector="Operações",
            category="ops_spreadsheet",
            title="Planilha comercial não atualiza o painel",
            description=(
                "A atualização parou depois que os nomes de duas colunas da planilha "
                "foram alterados."
            ),
            impact="impaired",
            impact_score=1,
            affected_people="multiple",
            affected_score=2,
            urgency="today",
            urgency_score=3,
            priority_score=6,
            calculated_priority="high",
            priority="high",
            status="resolved",
            assignee="Marina",
            guidance_title="Restauração da estrutura da planilha",
            guidance_body=(
                "1. Identificar as colunas renomeadas desde a última atualização válida.\n"
                "2. Restaurar os nomes e o formato esperados pelo modelo de importação.\n"
                "3. Reprocessar a atualização e conferir os indicadores antes de encerrar "
                "a solicitação."
            ),
            guidance_source="Solicitação simulada resolvida #1103",
        ),
    ]


def add_demo_history(item):
    item.events.append(RequestEvent(event="Solicitação criada"))
    if item.status in {"human_review", "resolved"}:
        item.events.append(RequestEvent(event="Encaminhada para a equipe"))
    if item.guidance_body:
        item.events.append(RequestEvent(event="Orientação reutilizável registrada"))
    if item.status == "resolved":
        item.events.append(RequestEvent(event="Demanda resolvida e encerrada"))


def seed_database():
    if Request.query.first():
        legacy = Request.query.filter_by(requester_name="Camilla Rozario").first()
        if legacy:
            legacy.requester_name = "Marina Alves"
        if not Request.query.filter_by(requester_name="Rafael Costa").first():
            demo = build_received_demo_request()
            demo.events.append(RequestEvent(event="Solicitação criada pelo setor Financeiro"))
            demo.events.append(RequestEvent(event="Encaminhada para a equipe"))
            db.session.add(demo)
        for demo in build_additional_received_demo_requests():
            if not Request.query.filter_by(title=demo.title).first():
                add_demo_history(demo)
                db.session.add(demo)
        db.session.commit()
        return
    samples = [
        build_received_demo_request(),
        Request(
            requester_name="Marina Alves",
            requester_sector="Operações",
            target_sector="Tecnologia",
            category="tech_access",
            title="Acesso ao sistema interno",
            description="Preciso de acesso ao sistema interno para a equipe.",
            impact="blocked",
            impact_score=2,
            affected_people="team",
            affected_score=1,
            urgency="today",
            urgency_score=3,
            priority_score=6,
            calculated_priority="high",
            priority="high",
            status="human_review",
            assignee="João",
        ),
        Request(
            requester_name="Ana Lima",
            requester_sector="Pessoas",
            target_sector="Operações",
            category="ops_registration",
            title="Cadastro de pessoa colaboradora",
            description="Cadastro de uma nova pessoa colaboradora.",
            impact="impaired",
            impact_score=1,
            affected_people="team",
            affected_score=1,
            urgency="week",
            urgency_score=1,
            priority_score=3,
            calculated_priority="medium",
            priority="medium",
            status="open",
        ),
        Request(
            requester_name="Eli Souza",
            requester_sector="Financeiro",
            target_sector="Operações",
            category="ops_spreadsheet",
            title="Atualização de planilha compartilhada",
            description="Atualização de uma planilha compartilhada.",
            impact="normal",
            impact_score=0,
            affected_people="self",
            affected_score=0,
            urgency="wait",
            urgency_score=0,
            priority_score=0,
            calculated_priority="low",
            priority="low",
            status="resolved",
            assignee="Ana",
        ),
        *build_additional_received_demo_requests(),
    ]
    for item in samples:
        add_demo_history(item)
    db.session.add_all(samples)
    db.session.commit()

