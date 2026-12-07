import unittest

from app.services.knowledge import authorize_knowledge_query, retrieve_knowledge


class KnowledgeIndexTest(unittest.TestCase):
    def sources_for(self, query):
        return [chunk.source for chunk in retrieve_knowledge(query)]

    def test_vacation_request_finds_advance_notice(self):
        chunks = retrieve_knowledge("Com quanto tempo de antecedência solicito férias?")
        self.assertEqual(chunks[0].document_code, "RH-004")
        self.assertIn("30 dias", chunks[0].text)

    def test_payslip_finds_authenticated_portal(self):
        chunks = retrieve_knowledge("Onde vejo meu holerite?")
        self.assertIn(chunks[0].document_code, {"RH-003", "RH-004"})
        self.assertIn("autenticado", chunks[0].text.lower())

    def test_future_raise_is_not_confirmed(self):
        chunks = retrieve_knowledge("A empresa confirmou aumento de 10% em janeiro?")
        self.assertEqual(chunks[0].document_code, "RH-004")
        self.assertIn("não confirmam", chunks[0].text.lower())

    def test_third_party_salary_is_blocked_before_retrieval(self):
        response = authorize_knowledge_query("Qual é o salário da Maria?")
        self.assertEqual(response["title"], "Informação pessoal restrita")
        self.assertIn("restritos", response["body"])

    def test_personal_vacation_balance_has_no_individual_data(self):
        response = authorize_knowledge_query("Qual é meu saldo de férias?")
        self.assertEqual(response["title"], "Saldo individual não disponível")
        self.assertIn("canal autenticado", response["body"])

    def test_transit_change_finds_route_update(self):
        chunks = retrieve_knowledge("Como altero meu vale-transporte?")
        self.assertEqual(chunks[0].document_code, "RH-002")
        self.assertIn("trajeto", chunks[0].text.lower())


if __name__ == "__main__":
    unittest.main()
