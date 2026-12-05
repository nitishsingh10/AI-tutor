"""Grounded, source-allowlisted Knowledge Retrieval abstraction."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from app.contracts.module import ConceptCard, ConceptSection


class RetrievedChunk(BaseModel):
    """A source-grounded snippet retrieved strictly from an approved Concept Card."""

    module_id: str
    section_id: str
    title: str
    source_page: str
    content: str
    score: float = Field(ge=0.0)


class KnowledgeRetriever(ABC):
    """Reusable retrieval interface decoupled from the tutoring engine."""

    @abstractmethod
    def retrieve(
        self,
        card: ConceptCard,
        query: str,
        *,
        include_reference_answer: bool = False,
        top_k: int = 4,
    ) -> list[RetrievedChunk]:
        """Retrieve relevant grounded chunks from the approved Concept Card."""


class StructuredSectionRetriever(KnowledgeRetriever):
    """Deterministic hybrid keyword/tag section retriever with strict allowlist."""

    def retrieve(
        self,
        card: ConceptCard,
        query: str,
        *,
        include_reference_answer: bool = False,
        top_k: int = 4,
    ) -> list[RetrievedChunk]:
        tokens = set(re.findall(r"[a-z0-9_]+", query.lower()))
        scored: list[tuple[float, ConceptSection]] = []

        for section in card.sections:
            if section.section_id == "reference_answer" and not include_reference_answer:
                continue
            text_tokens = set(
                re.findall(r"[a-z0-9_]+", f"{section.title} {section.content}".lower())
            )
            tag_tokens = {t.lower() for t in section.tags}
            overlap = len(tokens & text_tokens)
            tag_hits = len(tokens & tag_tokens) * 2.0
            # Always keep algorithm_steps and practice_problem relevant
            base_boost = (
                1.5
                if section.section_id in {"algorithm_steps", "practice_problem"}
                else 0.5
            )
            score = base_boost + overlap + tag_hits
            scored.append((score, section))

        scored.sort(key=lambda item: item[0], reverse=True)
        selected = scored[:top_k]
        return [
            RetrievedChunk(
                module_id=card.module_id,
                section_id=sec.section_id,
                title=sec.title,
                source_page=sec.source_page,
                content=sec.content,
                score=score,
            )
            for score, sec in selected
        ]
