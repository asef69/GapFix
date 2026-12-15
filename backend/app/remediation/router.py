from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.identity import get_current_student
from app.core.models import Student
from app.remediation.service import remediate
from app.retrieval.schemas import EvidenceItemOut

router = APIRouter(tags=["remediation"])


class RemediationIn(BaseModel):
    gap_id: str = Field(min_length=1, max_length=100)


class RemediationOut(BaseModel):
    """Contract C4 (docs/WORK_SPLIT.md section 4), plus status fields for honest UI states."""

    gap_id: str
    concept_id: str
    concept_name: str
    status: Literal["found", "no_reliable_source"]
    explanation: str | None
    explanation_source: Literal["gemini", "cache", "fallback"] | None
    evidence: EvidenceItemOut | None
    why_selected: str | None


@router.post("/remediation", response_model=RemediationOut)
def post_remediation(
    body: RemediationIn,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> RemediationOut:
    result = remediate(db, student.id, body.gap_id)
    return RemediationOut(
        gap_id=result.gap.gap_id,
        concept_id=result.gap.concept_id,
        concept_name=result.gap.concept_name,
        status=result.status,  # type: ignore[arg-type]
        explanation=result.explanation,
        explanation_source=result.explanation_source,  # type: ignore[arg-type]
        evidence=EvidenceItemOut.from_item(result.evidence) if result.evidence else None,
        why_selected=result.why_selected,
    )
