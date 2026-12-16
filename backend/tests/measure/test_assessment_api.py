"""Assessment API: sessions, phases, confidence-first answers, freshness, ownership."""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.assessment.models import Attempt, Question
from app.mastery.config import QUESTIONS_PER_CONCEPT

CONCEPTS = ["quadratic_formula", "completing_square"]


def _error_code(resp) -> str:
    return resp.json()["error"]["code"]


def _new_session(client, concepts=CONCEPTS) -> str:
    resp = client.post("/api/sessions", json={"concept_ids": concepts})
    assert resp.status_code == 201, resp.text
    return resp.json()["session_id"]


def _start(client, sid, phase):
    resp = client.post(f"/api/sessions/{sid}/phase/{phase}")
    assert resp.status_code == 200, resp.text
    return resp.json()


def _next(client, sid):
    resp = client.get(f"/api/sessions/{sid}/next-question")
    assert resp.status_code == 200, resp.text
    return resp.json()


def _correct_answer(db, question_id: str) -> str:
    db.expire_all()
    return db.get(Question, uuid.UUID(question_id)).correct_answer


def _answer(client, qid, answer, confidence=80):
    client.post(f"/api/questions/{qid}/confidence", json={"value": confidence})
    return client.post(f"/api/questions/{qid}/answer", json={"answer": answer})


def _finish_phase(client, db, sid, right=True):
    while not (nxt := _next(client, sid))["done"]:
        qid = nxt["question"]["question_id"]
        answer = _correct_answer(db, qid) if right else "123456"
        assert _answer(client, qid, answer).status_code == 200


# ---------------------------------------------------------------------------
# Concepts and sessions
# ---------------------------------------------------------------------------


def test_concepts_endpoint_lists_the_five_concepts(client):
    resp = client.get("/api/concepts")
    assert resp.status_code == 200
    ids = [c["id"] for c in resp.json()]
    assert ids == ["linear_equations", "systems_of_equations", "factoring", "quadratic_formula", "completing_square"]
    assert all(c["name"] and c["description"] for c in resp.json())


def test_create_session_validates_concepts(client):
    assert _error_code(client.post("/api/sessions", json={"concept_ids": []})) == "invalid_request"
    assert _error_code(client.post("/api/sessions", json={"concept_ids": ["calculus"]})) == "unknown_concept"
    resp = client.post("/api/sessions", json={"concept_ids": ["factoring", "factoring"]})
    assert resp.status_code == 201
    assert [c["id"] for c in resp.json()["concepts"]] == ["factoring"]


def test_another_student_cannot_see_or_answer(make_client):
    alice, bob = make_client(), make_client()
    sid = _new_session(alice)
    _start(alice, sid, "prove")
    qid = _next(alice, sid)["question"]["question_id"]

    assert _error_code(bob.get(f"/api/sessions/{sid}")) == "session_not_found"
    assert _error_code(bob.get(f"/api/sessions/{sid}/next-question")) == "session_not_found"
    assert _error_code(bob.post(f"/api/questions/{qid}/confidence", json={"value": 50})) == "question_not_found"
    assert _error_code(bob.post(f"/api/questions/{qid}/answer", json={"answer": "1"})) == "question_not_found"


def test_garbage_ids_are_not_found(client):
    assert _error_code(client.get("/api/sessions/not-a-uuid")) == "session_not_found"
    assert _error_code(client.post("/api/questions/xyz/confidence", json={"value": 50})) == "question_not_found"


# ---------------------------------------------------------------------------
# Phases
# ---------------------------------------------------------------------------


def test_phase_sizes_follow_config(client):
    sid = _new_session(client)
    for phase in ("warmup", "practice", "prove"):
        body = _start(client, sid, phase)
        assert body["progress"][phase]["total"] == QUESTIONS_PER_CONCEPT[phase] * len(CONCEPTS)


def test_starting_the_same_phase_twice_does_not_regenerate(client, db):
    sid = _new_session(client)
    _start(client, sid, "prove")
    first = _next(client, sid)["question"]["question_id"]
    _start(client, sid, "prove")
    assert _next(client, sid)["question"]["question_id"] == first
    count = len(db.scalars(select(Question).where(Question.session_id == uuid.UUID(sid))).all())
    assert count == QUESTIONS_PER_CONCEPT["prove"] * len(CONCEPTS)


def test_no_way_back_from_prove(client):
    sid = _new_session(client)
    _start(client, sid, "practice")
    _start(client, sid, "prove")
    resp = client.post(f"/api/sessions/{sid}/phase/practice")
    assert resp.status_code == 409 and _error_code(resp) == "closed_book_locked"


def test_phases_only_move_forward(client):
    sid = _new_session(client)
    _start(client, sid, "practice")
    resp = client.post(f"/api/sessions/{sid}/phase/warmup")
    assert resp.status_code == 409 and _error_code(resp) == "phase_passed"


def test_unknown_phase(client):
    sid = _new_session(client)
    assert _error_code(client.post(f"/api/sessions/{sid}/phase/retest")) == "unknown_phase"


def test_next_question_before_any_phase(client):
    sid = _new_session(client)
    resp = client.get(f"/api/sessions/{sid}/next-question")
    assert resp.status_code == 409 and _error_code(resp) == "phase_not_started"


def test_question_payload_hides_the_answer(client):
    sid = _new_session(client)
    _start(client, sid, "prove")
    q = _next(client, sid)["question"]
    assert set(q) == {
        "question_id", "session_id", "phase", "number", "total", "concept_id", "concept_name",
        "difficulty", "question_type", "prompt", "confidence",
    }
    assert q["number"] == 1 and q["phase"] == "prove"


# ---------------------------------------------------------------------------
# Confidence first
# ---------------------------------------------------------------------------


def test_answer_without_confidence_is_409(client):
    sid = _new_session(client)
    _start(client, sid, "prove")
    qid = _next(client, sid)["question"]["question_id"]
    resp = client.post(f"/api/questions/{qid}/answer", json={"answer": "1"})
    assert resp.status_code == 409
    assert resp.json() == {"error": {"code": "confidence_required", "message": "Choose how sure you are before answering."}}


def test_confidence_range_is_validated(client):
    sid = _new_session(client)
    _start(client, sid, "prove")
    qid = _next(client, sid)["question"]["question_id"]
    for bad in (-1, 101):
        resp = client.post(f"/api/questions/{qid}/confidence", json={"value": bad})
        assert resp.status_code == 422
    assert client.post(f"/api/questions/{qid}/confidence", json={"value": 60}).status_code == 200


def test_confidence_can_change_until_answered_and_is_returned(client, db):
    sid = _new_session(client)
    _start(client, sid, "prove")
    qid = _next(client, sid)["question"]["question_id"]
    client.post(f"/api/questions/{qid}/confidence", json={"value": 40})
    client.post(f"/api/questions/{qid}/confidence", json={"value": 100})
    assert _next(client, sid)["question"]["confidence"] == 100
    assert client.post(f"/api/questions/{qid}/answer", json={"answer": "7"}).status_code == 200
    resp = client.post(f"/api/questions/{qid}/confidence", json={"value": 20})
    assert resp.status_code == 409 and _error_code(resp) == "already_answered"
    attempt = db.scalar(select(Attempt).where(Attempt.question_id == uuid.UUID(qid)))
    assert attempt.confidence == 100 and attempt.confidence_at <= attempt.answered_at


# ---------------------------------------------------------------------------
# Answers
# ---------------------------------------------------------------------------


def test_practice_reveals_correctness(client, db):
    sid = _new_session(client)
    _start(client, sid, "practice")
    qid = _next(client, sid)["question"]["question_id"]
    correct = _correct_answer(db, qid)
    body = _answer(client, qid, correct).json()
    assert body["is_correct"] is True and body["correct_answer"] == correct

    qid2 = _next(client, sid)["question"]["question_id"]
    body2 = _answer(client, qid2, "123456").json()
    assert body2["is_correct"] is False and body2["correct_answer"] == _correct_answer(db, qid2)


def test_prove_hides_correctness(client, db):
    sid = _new_session(client)
    _start(client, sid, "prove")
    qid = _next(client, sid)["question"]["question_id"]
    body = _answer(client, qid, _correct_answer(db, qid)).json()
    assert body == {"question_id": qid, "phase": "prove", "accepted": True, "is_correct": None, "correct_answer": None}
    # ...but it was scored on the server.
    attempt = db.scalar(select(Attempt).where(Attempt.question_id == uuid.UUID(qid)))
    assert attempt.is_correct is True


def test_bad_format_is_not_counted_and_can_be_retried(client, db):
    sid = _new_session(client)
    _start(client, sid, "prove")
    qid = _next(client, sid)["question"]["question_id"]
    resp = _answer(client, qid, "import os")
    assert resp.status_code == 422 and _error_code(resp) == "answer_format"
    assert _next(client, sid)["question"]["question_id"] == qid  # still open
    assert client.post(f"/api/questions/{qid}/answer", json={"answer": _correct_answer(db, qid)}).status_code == 200


def test_one_answer_per_question(client):
    sid = _new_session(client)
    _start(client, sid, "prove")
    qid = _next(client, sid)["question"]["question_id"]
    assert _answer(client, qid, "1").status_code == 200
    resp = client.post(f"/api/questions/{qid}/answer", json={"answer": "2"})
    assert resp.status_code == 409 and _error_code(resp) == "already_answered"


def test_earlier_phase_questions_close_when_prove_starts(client):
    sid = _new_session(client)
    _start(client, sid, "practice")
    practice_qid = _next(client, sid)["question"]["question_id"]
    _start(client, sid, "prove")
    resp = client.post(f"/api/questions/{practice_qid}/confidence", json={"value": 50})
    assert resp.status_code == 409 and _error_code(resp) == "phase_closed"


def test_phase_runs_to_done(client, db):
    sid = _new_session(client)
    _start(client, sid, "warmup")
    _finish_phase(client, db, sid)
    assert _next(client, sid) == {"done": True, "question": None}
    state = client.get(f"/api/sessions/{sid}").json()
    assert state["progress"]["warmup"] == {"answered": 2, "total": 2}


# ---------------------------------------------------------------------------
# Freshness
# ---------------------------------------------------------------------------


def test_prove_never_repeats_warmup_or_practice(client, db):
    sid = _new_session(client)
    _start(client, sid, "warmup")
    _finish_phase(client, db, sid)
    _start(client, sid, "practice")
    _finish_phase(client, db, sid)
    _start(client, sid, "prove")

    rows = db.scalars(select(Question).where(Question.session_id == uuid.UUID(sid))).all()
    earlier = [q for q in rows if q.phase in ("warmup", "practice")]
    prove = [q for q in rows if q.phase == "prove"]
    assert prove and earlier
    assert {q.fingerprint for q in prove}.isdisjoint(q.fingerprint for q in earlier)
    assert {q.template_id for q in prove}.isdisjoint(q.template_id for q in earlier)
    for concept in CONCEPTS:
        before = {q.correct_answer for q in earlier if q.concept_id == concept}
        now = {q.correct_answer for q in prove if q.concept_id == concept}
        assert before.isdisjoint(now)


def test_a_second_session_gets_fresh_questions(client, db):
    first = _new_session(client)
    _start(client, first, "prove")
    second = _new_session(client)
    _start(client, second, "prove")
    rows = db.scalars(select(Question)).all()
    a = {q.fingerprint for q in rows if str(q.session_id) == first}
    b = {q.fingerprint for q in rows if str(q.session_id) == second}
    assert a and b and a.isdisjoint(b)
