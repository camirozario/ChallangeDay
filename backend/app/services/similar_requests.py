"""Select sanitized, resolved requests that can support a new suggestion."""

import math
import re
import unicodedata


STOP_WORDS = {
    "a", "ao", "as", "com", "da", "das", "de", "do", "dos", "e", "em",
    "eu", "me", "meu", "minha", "na", "no", "o", "os", "ou", "para",
    "por", "preciso", "que", "uma", "um",
}


def _normalize(value):
    normalized = unicodedata.normalize("NFKD", str(value or "").lower())
    return "".join(character for character in normalized if not unicodedata.combining(character))


def _tokens(value):
    return {
        token
        for token in re.findall(r"[a-z0-9]+", _normalize(value))
        if len(token) > 2 and token not in STOP_WORDS
    }


def _text_similarity(left, right):
    left_tokens = _tokens(left)
    right_tokens = _tokens(right)
    if not left_tokens or not right_tokens:
        return 0
    return len(left_tokens & right_tokens) / math.sqrt(len(left_tokens) * len(right_tokens))


def _guidance(candidate):
    guidance = candidate.get("guidance") or {}
    return {
        "title": str(guidance.get("title") or candidate.get("guidanceTitle") or "").strip(),
        "body": str(guidance.get("body") or candidate.get("guidanceBody") or "").strip(),
        "source": str(guidance.get("source") or candidate.get("guidanceSource") or "").strip(),
    }


def rank_similar_requests(item, candidates, limit=2, minimum_score=0.36):
    """Return only resolved cases with reusable guidance and no requester identity."""
    current_text = f"{item.title} {item.description}"
    ranked = []
    for candidate in candidates or []:
        if candidate.get("status") != "resolved":
            continue
        guidance = _guidance(candidate)
        if not guidance["body"]:
            continue
        candidate_text = f"{candidate.get('title', '')} {candidate.get('description', '')}"
        score = 0.55 * _text_similarity(current_text, candidate_text)
        if candidate.get("category") == item.category:
            score += 0.25
        if _normalize(candidate.get("targetSector")) == _normalize(item.target_sector):
            score += 0.20
        if score < minimum_score:
            continue
        ranked.append(
            (
                score,
                {
                    "id": candidate.get("id"),
                    "title": str(candidate.get("title", "")).strip(),
                    "description": str(candidate.get("description", "")).strip(),
                    "category": str(candidate.get("category", "")).strip(),
                    "target_sector": str(candidate.get("targetSector", "")).strip(),
                    "resolution": guidance["body"],
                    "source": guidance["source"] or f"Solicitação resolvida #{candidate.get('id')}",
                    "similarity": round(score, 3),
                },
            )
        )
    ranked.sort(key=lambda result: result[0], reverse=True)
    return [case for _, case in ranked[:limit]]
