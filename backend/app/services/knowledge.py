"""Lightweight, local RAG index for the fictitious Pulse knowledge base."""

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import re
import unicodedata


KNOWLEDGE_DIRECTORY = Path(__file__).resolve().parents[2] / "knowledge"
SECTION_PATTERN = re.compile(r"^(\d+)\.\s+(.+)$")
QUESTION_PATTERN = re.compile(r"^P:\s*(.+)$")

STOP_WORDS = {
    "a", "ao", "aos", "as", "com", "como", "da", "das", "de", "do", "dos",
    "e", "em", "essa", "esse", "esta", "este", "eu", "me", "meu", "minha",
    "na", "nas", "no", "nos", "o", "os", "ou", "para", "por", "qual", "que",
    "se", "ser", "um", "uma",
}

KNOWLEDGE_TERMS = {
    "aumento", "beneficio", "ferias", "folha", "holerite", "pagamento", "rh",
    "salario", "saldo", "transporte", "vale", "remuneracao",
}


@dataclass(frozen=True)
class KnowledgeChunk:
    document_title: str
    document_code: str
    section: str
    text: str
    vector: dict[str, float]

    @property
    def source(self):
        return f"{self.document_code} · {self.section}"


def _normalize(value):
    normalized = unicodedata.normalize("NFKD", value.lower())
    return "".join(character for character in normalized if not unicodedata.combining(character))


def _tokens(value):
    return [
        token
        for token in re.findall(r"[a-z0-9]+", _normalize(value))
        if len(token) > 1 and token not in STOP_WORDS
    ]


def _document_metadata(lines):
    title = lines[0].replace("PULSE DOCUMENTO FICTÍCIO — ", "").strip().title()
    code_match = re.search(r"Código:\s*([^|]+)", "\n".join(lines[:3]))
    return title, code_match.group(1).strip() if code_match else "SEM-CÓDIGO"


def _parse_document(path):
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    title, code = _document_metadata(lines)
    chunks = []
    current_section = None
    current_lines = []

    def append_current():
        if current_section and current_lines:
            chunks.append((title, code, current_section, " ".join(current_lines)))

    for line in lines[2:]:
        if not line:
            continue
        section_match = SECTION_PATTERN.match(line)
        question_match = QUESTION_PATTERN.match(line)
        if section_match:
            append_current()
            current_section = section_match.group(2).title()
            current_lines = []
        elif question_match:
            append_current()
            current_section = question_match.group(1)
            current_lines = [line]
        elif current_section:
            current_lines.append(line)
    append_current()
    return chunks


def _tf_idf_vectors(raw_chunks):
    token_lists = [_tokens(" ".join(raw_chunk)) for raw_chunk in raw_chunks]
    token_sets = [set(tokens) for tokens in token_lists]
    document_frequency = {}
    for token_set in token_sets:
        for token in token_set:
            document_frequency[token] = document_frequency.get(token, 0) + 1

    vectors = []
    chunk_count = len(raw_chunks)
    for tokens, token_set in zip(token_lists, token_sets):
        frequencies = {token: tokens.count(token) for token in token_set}
        vector = {
            token: (1 + math.log(frequency))
            * (math.log((chunk_count + 1) / (document_frequency[token] + 1)) + 1)
            for token, frequency in frequencies.items()
        }
        norm = math.sqrt(sum(weight * weight for weight in vector.values())) or 1
        vectors.append({token: weight / norm for token, weight in vector.items()})
    return vectors, document_frequency, chunk_count


class KnowledgeIndex:
    def __init__(self, directory=KNOWLEDGE_DIRECTORY):
        raw_chunks = []
        for path in sorted(Path(directory).glob("*.txt")):
            raw_chunks.extend(_parse_document(path))
        vectors, self.document_frequency, self.chunk_count = _tf_idf_vectors(raw_chunks)
        self.chunks = [
            KnowledgeChunk(title, code, section, text, vector)
            for (title, code, section, text), vector in zip(raw_chunks, vectors)
        ]

    def _query_vector(self, query):
        tokens = _tokens(query)
        frequencies = {token: tokens.count(token) for token in set(tokens)}
        vector = {
            token: (1 + math.log(frequency))
            * (math.log((self.chunk_count + 1) / (self.document_frequency.get(token, 0) + 1)) + 1)
            for token, frequency in frequencies.items()
        }
        norm = math.sqrt(sum(weight * weight for weight in vector.values())) or 1
        return {token: weight / norm for token, weight in vector.items()}

    def search(self, query, limit=3, minimum_score=0.08):
        query_vector = self._query_vector(query)
        ranked = []
        for chunk in self.chunks:
            score = sum(weight * chunk.vector.get(token, 0) for token, weight in query_vector.items())
            if score >= minimum_score:
                ranked.append((score, chunk))
        ranked.sort(key=lambda result: result[0], reverse=True)
        return [chunk for _, chunk in ranked[:limit]]


@lru_cache(maxsize=1)
def get_knowledge_index():
    return KnowledgeIndex()


def is_knowledge_query(query):
    return bool(set(_tokens(query)) & KNOWLEDGE_TERMS)


def retrieve_knowledge(query, limit=3):
    return get_knowledge_index().search(query, limit=limit)


def authorize_knowledge_query(query):
    """Block restricted retrieval before any document search or LLM call."""
    normalized = _normalize(query)
    salary_terms = ("salario", "remuneracao", "quanto ganha", "holerite")
    third_party_markers = (
        "da maria", "do joao", "da ana", "do funcionario", "da funcionaria",
        "de outro funcionario", "de outra pessoa", "dele", "dela",
    )
    if any(term in normalized for term in salary_terms) and any(
        marker in normalized for marker in third_party_markers
    ):
        return {
            "found": True,
            "title": "Informação pessoal restrita",
            "body": (
                "Não posso fornecer salário, holerite ou remuneração de outra pessoa. "
                "Esses dados pessoais são restritos e exigem autenticação e autorização válidas."
            ),
            "source": "TI-001 · Dados pessoais e salariais",
        }

    if "saldo" in normalized and "ferias" in normalized and any(
        marker in f" {normalized} " for marker in (" meu ", " minha ", " individual ")
    ):
        return {
            "found": True,
            "title": "Saldo individual não disponível",
            "body": (
                "Não há dados individuais de saldo de férias nos documentos disponíveis. "
                "Consulte o canal autenticado do RH para acessar essa informação."
            ),
            "source": "RH-001 · Limitações; TI-001 · Dados pessoais e salariais",
        }
    return None
