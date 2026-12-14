from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.identity import get_current_student
from app.core.models import Student
from app.retrieval.schemas import EvidenceOut
from app.retrieval.search import find_evidence

router = APIRouter(tags=["retrieval"])


@router.get("/evidence", response_model=EvidenceOut)
def get_evidence(
    concept_id: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> EvidenceOut:
    """Contract C2: passages from the student's own documents for one concept."""
    return EvidenceOut.from_result(find_evidence(db, student.id, concept_id))
