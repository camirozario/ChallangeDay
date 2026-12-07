import unittest
from types import SimpleNamespace

from app.services.similar_requests import rank_similar_requests


class SimilarRequestsTest(unittest.TestCase):
    def test_ranks_resolved_case_and_removes_requester_identity(self):
        item = SimpleNamespace(
            title="Fornecedor duplicado no cadastro",
            description="Encontrei dois registros com o mesmo CNPJ.",
            category="registration",
            target_sector="Operações",
        )
        candidates = [
            {
                "id": 1102,
                "title": "Duplicidade no cadastro de fornecedor",
                "description": "O mesmo fornecedor aparecia duas vezes com o mesmo CNPJ.",
                "requesterName": "Nome que não deve sair",
                "targetSector": "Operações",
                "category": "registration",
                "status": "resolved",
                "guidance": {
                    "body": "Comparar o CNPJ dos registros.",
                    "source": "Solicitação simulada resolvida #1102",
                },
            }
        ]

        result = rank_similar_requests(item, candidates)

        self.assertEqual(result[0]["id"], 1102)
        self.assertNotIn("requesterName", result[0])
        self.assertNotIn("Nome que não deve sair", str(result[0]))

    def test_ignores_unresolved_or_unanswered_requests(self):
        item = SimpleNamespace(
            title="Planilha não atualiza",
            description="Erro na planilha.",
            category="spreadsheet",
            target_sector="Operações",
        )
        candidates = [
            {
                "id": 1,
                "title": "Planilha não atualiza",
                "description": "Erro na planilha.",
                "targetSector": "Operações",
                "category": "spreadsheet",
                "status": "human_review",
                "guidance": {"body": "Ainda não validado."},
            },
            {
                "id": 2,
                "title": "Planilha não atualiza",
                "description": "Erro na planilha.",
                "targetSector": "Operações",
                "category": "spreadsheet",
                "status": "resolved",
                "guidance": None,
            },
        ]

        self.assertEqual(rank_similar_requests(item, candidates), [])


if __name__ == "__main__":
    unittest.main()
