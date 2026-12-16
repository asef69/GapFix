"""Concept list API (contract C1). Mounted under /api by app/main.py."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.concepts.concepts import CONCEPTS

router = APIRouter(tags=["concepts"])


class ConceptOut(BaseModel):
    id: str
    name: str
    description: str
    prerequisites: list[str]


@router.get("/concepts", response_model=list[ConceptOut])
def list_concepts() -> list[ConceptOut]:
    return [
        ConceptOut(id=c.id, name=c.name, description=c.description, prerequisites=list(c.prerequisites))
        for c in CONCEPTS
    ]
