import io
import json
import os
import tempfile
import unittest
from datetime import date, timedelta
from unittest import mock

from app import create_app


class PulseApiTest(unittest.TestCase):
    def setUp(self):
        self.environment = mock.patch.dict(os.environ, {"GROQ_API_KEY": ""})
        self.environment.start()
        self.uploads = tempfile.TemporaryDirectory()
        self.app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "UPLOAD_FOLDER": self.uploads.name,
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.uploads.cleanup()
        self.environment.stop()

    def create_request(self, category="access", **changes):
        payload = {
            "requesterName": "Pessoa Teste",
            "requesterSector": "Operações",
            "targetSector": "Tecnologia",
            "category": category,
            "desiredDate": (date.today() + timedelta(days=10)).isoformat(),
            "title": "Solicitação de teste",
            "description": "Solicitação criada durante o teste automatizado.",
            "impact": "normal",
            "affectedPeople": "self",
            "urgency": "wait",
        }
        payload.update(changes)
        response = self.client.post(
            "/api/requests",
            json=payload,
        )
        self.assertEqual(response.status_code, 201)
        return response.get_json()

    def test_health_and_frontend(self):
        with self.client.get("/api/health") as health:
            self.assertEqual(health.status_code, 200)
        with self.client.get("/") as frontend:
            self.assertEqual(frontend.status_code, 200)
            self.assertIn(b"Pulse", frontend.data)
        with self.client.get("/styles.css") as stylesheet:
            self.assertEqual(stylesheet.status_code, 200)
        with self.client.get("/app.js") as javascript:
            self.assertEqual(javascript.status_code, 200)
            self.assertIn(b"Marina Alves", javascript.data)
            self.assertIn(b"mobile-menu", javascript.data)
            self.assertIn(b"toggle-sidebar", javascript.data)
            self.assertIn(b"sidebarCollapsed", javascript.data)
            self.assertIn(b"zappts-signature", javascript.data)
            self.assertIn(b"myRequests", javascript.data)
            self.assertIn(b"receivedRequests", javascript.data)
            self.assertIn(b"confirmation-dialog", javascript.data)
            self.assertIn(b"confirm-human-request", javascript.data)
            self.assertIn(b"toggle-request-details", javascript.data)
            self.assertIn(b"Ocultar", javascript.data)
            self.assertIn(b"inline-details-row", javascript.data)
            self.assertIn(b"orderReceivedRequests", javascript.data)
            self.assertIn(b"PRIORITY_ORDER", javascript.data)
            self.assertIn(b'human_review: "Pendente"', javascript.data)
            self.assertIn(b"CATEGORIES_BY_SECTOR", javascript.data)
            self.assertIn(b"Interpretado pela IA", javascript.data)
            self.assertIn(b"request-overdue", javascript.data)
            self.assertIn(b"request-resolved", javascript.data)
            self.assertIn(b"wasReceivedByHumanTeam", javascript.data)
            self.assertNotIn(b"window.alert", javascript.data)
        requests = self.client.get("/api/requests").get_json()
        received_demo = next(
            item for item in requests if item["requesterName"] == "Rafael Costa"
        )
        self.assertEqual(received_demo["requesterSector"], "Financeiro")
        self.assertEqual(received_demo["targetSector"], "Operações")
        self.assertEqual(received_demo["title"], "Acesso ao painel de indicadores")
        self.assertEqual(received_demo["status"], "human_review")
        reusable_demo = next(
            item for item in requests if item["title"] == "Duplicidade no cadastro de fornecedor"
        )
        self.assertEqual(reusable_demo["status"], "resolved")
        self.assertEqual(reusable_demo["category"], "ops_registration")
        self.assertEqual(
            reusable_demo["guidance"]["source"],
            "Solicitação simulada resolvida #1102",
        )

    def test_guidance_and_resolution_flow(self):
        item = self.create_request("access")
        guidance = self.client.post(f"/api/requests/{item['id']}/guidance")
        self.assertEqual(guidance.status_code, 200)
        self.assertEqual(guidance.get_json()["status"], "guidance_found")
        resolved = self.client.post(f"/api/requests/{item['id']}/resolve")
        self.assertEqual(resolved.get_json()["status"], "resolved")

    def test_groq_generates_contextual_guidance(self):
        item = self.create_request(
            "access",
            targetSector="Operações",
            title="Acesso ao painel financeiro",
            description="Preciso consultar o fechamento mensal sem permissão de edição.",
        )
        generated = {
            "title": "Acesso de leitura ao painel financeiro",
            "summary": "A solicitação deve especificar acesso somente para consulta.",
            "steps": [
                "Confirme o nome do painel e solicite o perfil somente leitura.",
                "Encaminhe a justificativa para Tecnologia sem incluir credenciais.",
            ],
            "needs_human_review": False,
        }
        api_response = {
            "choices": [{"message": {"content": json.dumps(generated)}}]
        }
        response_context = mock.MagicMock()
        response_context.__enter__.return_value.read.return_value = json.dumps(
            api_response
        ).encode("utf-8")

        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}), mock.patch(
            "app.services.guidance.urlopen", return_value=response_context
        ) as mocked_urlopen:
            response = self.client.post(f"/api/requests/{item['id']}/guidance")

        payload = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["status"], "guidance_found")
        self.assertEqual(payload["guidance"]["title"], generated["title"])
        self.assertIn("perfil somente leitura", payload["guidance"]["body"])
        self.assertIn("Groq", payload["guidance"]["source"])
        sent_request = mocked_urlopen.call_args.args[0]
        sent_payload = json.loads(sent_request.data.decode("utf-8"))
        prompt = sent_payload["messages"][1]["content"]
        self.assertIn("Acesso ao painel financeiro", prompt)
        self.assertIn("Operações", prompt)
        self.assertIn("SOLICITAÇÕES RESOLVIDAS SEMELHANTES", prompt)
        self.assertIn("Solicitação simulada resolvida #1101", prompt)

    def test_human_review_flow(self):
        item = self.create_request("other")
        response = self.client.post(f"/api/requests/{item['id']}/guidance")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "human_review")
        self.assertEqual(response.get_json()["requesterName"], "Pessoa Teste")

    def test_resolved_request_can_support_a_new_suggestion(self):
        item = self.create_request(
            "registration",
            targetSector="Operações",
            title="Fornecedor duplicado no cadastro",
            description="Identificamos dois registros com o mesmo CNPJ na base de fornecedores.",
        )
        response = self.client.post(f"/api/requests/{item['id']}/guidance")
        payload = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["status"], "guidance_found")
        self.assertIn("CNPJ", payload["guidance"]["body"])
        self.assertEqual(
            payload["guidance"]["source"],
            "Solicitação simulada resolvida #1102",
        )

    def test_system_priority_ranges_and_critical_override(self):
        low = self.create_request()
        medium = self.create_request(impact="blocked", affectedPeople="team")
        high = self.create_request(
            impact="blocked",
            affectedPeople="multiple",
            desiredDate=(date.today() + timedelta(days=5)).isoformat(),
        )
        critical = self.create_request(criticalIncident=True)
        due_today = self.create_request(desiredDate=date.today().isoformat())
        self.assertEqual(low["priority"], "low")
        self.assertEqual(low["priorityScore"], 0)
        self.assertEqual(medium["priority"], "medium")
        self.assertEqual(medium["priorityScore"], 3)
        self.assertEqual(high["priority"], "high")
        self.assertEqual(high["priorityScore"], 5)
        self.assertEqual(critical["priority"], "high")
        self.assertEqual(critical["priorityScore"], 0)
        self.assertEqual(due_today["urgency"], "today")
        self.assertEqual(due_today["urgencyScore"], 3)
        self.assertEqual(due_today["priority"], "medium")

    def test_team_can_review_priority(self):
        item = self.create_request()
        response = self.client.patch(
            f"/api/requests/{item['id']}",
            json={
                "priority": "high",
                "historyEvent": "Prioridade revisada pela equipe para Alta",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["priority"], "high")

    def test_team_can_reopen_completed_request(self):
        item = self.create_request("other")
        self.client.post(f"/api/requests/{item['id']}/resolve")
        response = self.client.patch(
            f"/api/requests/{item['id']}",
            json={
                "status": "human_review",
                "historyEvent": "Solicitação marcada como não concluída",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "human_review")

    def test_human_team_can_resolve_request(self):
        item = self.create_request("other")
        human_review = self.client.post(f"/api/requests/{item['id']}/guidance")
        self.assertEqual(human_review.get_json()["status"], "human_review")
        resolved = self.client.post(f"/api/requests/{item['id']}/resolve")
        payload = resolved.get_json()
        self.assertEqual(resolved.status_code, 200)
        self.assertEqual(payload["status"], "resolved")
        self.assertEqual(payload["history"][-1]["event"], "Demanda resolvida e encerrada")

    def test_attachment_upload_and_delete(self):
        item = self.create_request()
        response = self.client.post(
            f"/api/requests/{item['id']}/attachments",
            data={"file": (io.BytesIO(b"pulse"), "briefing.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["name"], "briefing.txt")
        attachment_id = response.get_json()["id"]
        deleted = self.client.delete(
            f"/api/requests/{item['id']}/attachments/{attachment_id}"
        )
        self.assertEqual(deleted.status_code, 204)
        updated = self.client.get(f"/api/requests/{item['id']}").get_json()
        self.assertEqual(updated["attachments"], [])
        self.assertEqual(updated["history"][-1]["event"], "Anexo removido: briefing.txt")

    def test_required_fields(self):
        response = self.client.post("/api/requests", json={"requesterName": ""})
        self.assertEqual(response.status_code, 400)
        self.assertIn("fields", response.get_json())

    def test_category_must_belong_to_target_sector(self):
        response = self.client.post(
            "/api/requests",
            json={
                "requesterName": "Pessoa Teste",
                "requesterSector": "Operações",
                "targetSector": "Financeiro",
                "category": "tech_access",
                "desiredDate": (date.today() + timedelta(days=3)).isoformat(),
                "title": "Categoria incompatível",
                "description": "Teste de validação da categoria por setor.",
                "impact": "normal",
                "affectedPeople": "self",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["fields"], ["category"])


if __name__ == "__main__":
    unittest.main()
