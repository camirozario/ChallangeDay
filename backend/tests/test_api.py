import io
import tempfile
import unittest

from app import create_app


class PulseApiTest(unittest.TestCase):
    def setUp(self):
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

    def create_request(self, category="access"):
        response = self.client.post(
            "/api/requests",
            json={
                "requesterName": "Pessoa Teste",
                "requesterSector": "Operações",
                "category": category,
                "description": "Solicitação criada durante o teste automatizado.",
                "priority": "medium",
            },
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
            self.assertIn(b"toggle-sidebar", javascript.data)
            self.assertIn(b"zappts-signature", javascript.data)

    def test_guidance_and_resolution_flow(self):
        item = self.create_request("access")
        guidance = self.client.post(f"/api/requests/{item['id']}/guidance")
        self.assertEqual(guidance.status_code, 200)
        self.assertEqual(guidance.get_json()["status"], "guidance_found")
        resolved = self.client.post(f"/api/requests/{item['id']}/resolve")
        self.assertEqual(resolved.get_json()["status"], "resolved")

    def test_human_review_flow(self):
        item = self.create_request("other")
        response = self.client.post(f"/api/requests/{item['id']}/guidance")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "human_review")

    def test_attachment_upload(self):
        item = self.create_request()
        response = self.client.post(
            f"/api/requests/{item['id']}/attachments",
            data={"file": (io.BytesIO(b"pulse"), "briefing.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["name"], "briefing.txt")

    def test_required_fields(self):
        response = self.client.post("/api/requests", json={"requesterName": ""})
        self.assertEqual(response.status_code, 400)
        self.assertIn("fields", response.get_json())


if __name__ == "__main__":
    unittest.main()
