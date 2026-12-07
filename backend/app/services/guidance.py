"""Replace this adapter when the real LLM/RAG service is available."""


def find_guidance(request):
    if request.category == "access":
        return {
            "found": True,
            "title": "Como solicitar acesso a um sistema interno",
            "body": (
                "1. Identifique o sistema e o perfil de acesso necessário.\n"
                "2. Registre a justificativa e a aprovação da liderança.\n"
                "3. Encaminhe a solicitação para a equipe responsável.\n"
                "4. Aguarde a confirmação antes de compartilhar credenciais."
            ),
            "source": "Base demonstrativa do Pulse — substitua pelo conector de conhecimento",
        }

    return {"found": False}

