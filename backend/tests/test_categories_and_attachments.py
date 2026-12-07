import base64
from datetime import date
from io import BytesIO
from types import SimpleNamespace
import unittest

import openpyxl

from app.services.attachment_context import extract_payload_attachment_context
from app.services.categories import CATEGORIES_BY_SECTOR, is_valid_category
from app.services.guidance import _groq_payload, _guidance_source


class CategoriesAndAttachmentsTest(unittest.TestCase):
    def test_every_sector_has_conditional_other_category(self):
        self.assertEqual(len(CATEGORIES_BY_SECTOR), 6)
        for sector, categories in CATEGORIES_BY_SECTOR.items():
            self.assertTrue(categories)
            self.assertTrue(any(code.endswith("_other") for code in categories), sector)
            for category in categories:
                self.assertTrue(is_valid_category(sector, category))

    def test_extracts_text_and_ignores_image(self):
        payload = {
            "interpretableAttachments": [
                {"name": "contexto.txt", "content": "Falha ao importar o centro de custo 42."},
                {
                    "name": "evidencia.png",
                    "contentBase64": base64.b64encode(b"fake image").decode("ascii"),
                },
            ]
        }

        context = extract_payload_attachment_context(payload)

        self.assertIn("contexto.txt", context)
        self.assertIn("centro de custo 42", context)
        self.assertNotIn("evidencia.png", context)

    def test_extracts_xlsx_cells(self):
        workbook = openpyxl.Workbook()
        worksheet = workbook.active
        worksheet.title = "Fornecedores"
        worksheet.append(["CNPJ", "Status"])
        worksheet.append(["00.000.000/0001-00", "Duplicado"])
        stream = BytesIO()
        workbook.save(stream)
        workbook.close()
        payload = {
            "interpretableAttachments": [
                {
                    "name": "fornecedores.xlsx",
                    "contentBase64": base64.b64encode(stream.getvalue()).decode("ascii"),
                }
            ]
        }

        context = extract_payload_attachment_context(payload)

        self.assertIn("Planilha: Fornecedores", context)
        self.assertIn("00.000.000/0001-00", context)
        self.assertIn("Duplicado", context)

    def test_extracted_attachment_is_added_to_llm_context(self):
        item = SimpleNamespace(
            title="Revisar centro de custo",
            description="Validar os dados anexados.",
            requester_sector="Operações",
            target_sector="Financeiro",
            category="fin_cost_center",
            desired_date=date(2026, 12, 10),
            impact="normal",
            affected_people="self",
            urgency="week",
            priority="low",
            critical_incident=False,
        )

        payload = _groq_payload(
            item,
            "test-model",
            attachment_context="[Anexo interpretado: custos.txt]\nCentro de custo 42",
        )
        prompt = payload["messages"][1]["content"]

        self.assertIn("custos.txt", prompt)
        self.assertIn("Centro de custo 42", prompt)
        self.assertIn(
            "Anexo interpretado: custos.txt",
            _guidance_source(
                "test-model",
                [],
                [],
                "[Anexo interpretado: custos.txt]\nCentro de custo 42",
            ),
        )


if __name__ == "__main__":
    unittest.main()
