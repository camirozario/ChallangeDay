import os
from pathlib import Path

from flask import Flask, send_from_directory
from flask_cors import CORS

from .extensions import db
from .models import Request, RequestEvent
from .routes import api


BASE_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BASE_DIR.parent
FRONTEND_DIR = PROJECT_DIR / "frontend"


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


def seed_database():
    if Request.query.first():
        legacy = Request.query.filter_by(requester_name="Camilla Rozario").first()
        if legacy:
            legacy.requester_name = "Marina Alves"
            db.session.commit()
        return
    samples = [
        Request(
            requester_name="Marina Alves",
            requester_sector="Operações",
            category="access",
            description="Preciso de acesso ao sistema interno para a equipe.",
            priority="high",
            status="human_review",
            assignee="João",
        ),
        Request(
            requester_name="Ana Lima",
            requester_sector="Pessoas",
            category="registration",
            description="Cadastro de uma nova pessoa colaboradora.",
            priority="medium",
            status="open",
        ),
        Request(
            requester_name="Eli Souza",
            requester_sector="Financeiro",
            category="spreadsheet",
            description="Atualização de uma planilha compartilhada.",
            priority="low",
            status="resolved",
            assignee="Ana",
        ),
    ]
    for item in samples:
        item.events.append(RequestEvent(event="Solicitação criada"))
        if item.status == "human_review":
            item.events.append(RequestEvent(event="Encaminhada para a equipe"))
    db.session.add_all(samples)
    db.session.commit()

