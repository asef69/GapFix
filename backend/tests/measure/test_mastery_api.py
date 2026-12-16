"""Finishing PROVE IT, results, gap map, C3, retest, progress, C6."""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.assessment.models import AssessmentSession, Question
from app.mastery import service as mastery_service
from app.mastery.models import LearningGap, MasteryRecord
from app.questions.solutions import has_attempt, worked_solution

QF, CS, LE = "quadratic_formula", "completing_square", "linear_equations"
WRONG = {"number": "123456", "root_set": "123456", "pair": "(123456, 1)"}


def _code(resp) -> str:
    return resp.json()["error"]["code"]


def _row(db, qid: str) -> Question:
    db.expire_all()
    return db.get(Question, uuid.UUID(qid))


def _answer_all(client, db, sid, decide, confidence=90):
    """Answer every open question of the session's current phase; decide(question) -> right?"""
    while not (nxt := client.get(f"/api/sessions/{sid}/next-question").json())["done"]:
        qid = nxt["question"]["question_id"]
        q = _row(db, qid)
        answer = q.correct_answer if decide(q) else WRONG[q.question_type]
        assert client.post(f"/api/questions/{qid}/confidence", json={"value": confidence}).status_code == 200
        assert client.post(f"/api/questions/{qid}/answer", json={"answer": answer}).status_code == 200


def _new(client, concepts):
    return client.post("/api/sessions", json={"concept_ids": concepts}).json()["session_id"]


def _prove(client, db, concepts, decide, confidence=90, practice=None):
    """Run a full session up to a completed PROVE IT; returns (session_id, results json)."""
    sid = _new(client, concepts)
    if practice is not None:
        client.post(f"/api/sessions/{sid}/phase/practice")
        _answer_all(client, db, sid, practice, confidence)
    client.post(f"/api/sessions/{sid}/phase/prove")
    _answer_all(client, db, sid, decide, confidence)
    resp = client.post(f"/api/sessions/{sid}/prove/complete")
    assert resp.status_code == 200, resp.text
    return sid, resp.json()


def wrong_first_n(concept, n):
    """Get the first n questions of `concept` wrong (they are the easiest, difficulty 1 first)."""
    seen: dict[str, int] = {}

    def decide(q: Question) -> bool:
        if q.concept_id != concept:
            return True
        seen[concept] = seen.get(concept, 0) + 1
        return seen[concept] > n

    return decide


def _by_concept(results):
    return {c["concept_id"]: c for c in results["concepts"]}


# ---------------------------------------------------------------------------
# Finishing PROVE IT
# ---------------------------------------------------------------------------


def test_complete_requires_every_question(client, db):
    sid = _new(client, [QF])
    client.post(f"/api/sessions/{sid}/phase/prove")
    resp = client.post(f"/api/sessions/{sid}/prove/complete")
    assert resp.status_code == 409 and _code(resp) == "check_incomplete"
    assert "5 questions are still unanswered" in resp.json()["error"]["message"]


def test_complete_before_prove_started(client):
    sid = _new(client, [QF])
    resp = client.post(f"/api/sessions/{sid}/prove/complete")
    assert resp.status_code == 409 and _code(resp) == "prove_not_started"


def test_results_before_complete(client):
    sid = _new(client, [QF])
    resp = client.get(f"/api/sessions/{sid}/results")
    assert resp.status_code == 409 and _code(resp) == "results_not_ready"


def test_results_scores_levels_and_gaps(client, db):
    # QF: 3 of 5 wrong -> 40 % learning gap. LE: all right -> cleared.
    sid, res = _prove(client, db, [LE, QF], wrong_first_n(QF, 3))
    by = _by_concept(res)
    assert by[LE]["level"] == "cleared" and by[LE]["gap_id"] is None
    qf = by[QF]
    assert qf["stats"]["score"] == 40.0 and qf["level"] == "learning_gap"
    assert qf["stats"]["confidence"] == 90.0 and qf["stats"]["confidence_gap"] == 50.0
    assert qf["gap_type"] == "concept" and qf["gap_id"] and qf["gap_status"] == "open"
    assert res["overall"]["correct"] == 7 and res["overall"]["attempted"] == 10
    assert res["overall"]["score"] == 70.0 and res["overall"]["confidence_gap"] == 20.0
    assert res["summary"] == "Strong on solving linear equations; the quadratic formula needs work."
    # One gap row, only for the gap concept.
    gaps = db.scalars(select(LearningGap).where(LearningGap.session_id == uuid.UUID(sid))).all()
    assert [g.concept_id for g in gaps] == [QF]


def test_needs_reinforcement_band_is_reachable(client, db):
    _, res = _prove(client, db, [CS], wrong_first_n(CS, 2))  # 3 of 5 = 60 %
    cs = _by_concept(res)[CS]
    assert cs["stats"]["score"] == 60.0 and cs["level"] == "needs_reinforcement" and cs["gap_id"]


def test_complete_is_idempotent(client, db):
    sid, first = _prove(client, db, [QF], wrong_first_n(QF, 3))
    again = client.post(f"/api/sessions/{sid}/prove/complete").json()
    assert again == first
    assert len(db.scalars(select(LearningGap)).all()) == 1
    assert len(db.scalars(select(MasteryRecord)).all()) == 1


def test_practice_stats_in_results(client, db):
    _, res = _prove(client, db, [QF], wrong_first_n(QF, 3), practice=lambda q: True)
    assert res["practice"]["score"] == 100.0 and res["practice"]["attempted"] == 3


def test_gap_map_endpoint_matches_results(client, db):
    sid, res = _prove(client, db, [LE, QF], wrong_first_n(QF, 3))
    assert client.get(f"/api/sessions/{sid}/gaps").json() == res


def test_session_is_locked_after_complete(client, db):
    sid, _ = _prove(client, db, [QF], wrong_first_n(QF, 3))
    resp = client.post(f"/api/sessions/{sid}/phase/prove")
    assert resp.status_code == 409 and _code(resp) == "session_complete"


# ---------------------------------------------------------------------------
# Contract C3
# ---------------------------------------------------------------------------


def test_c3_gap_endpoint(client, db):
    _, res = _prove(client, db, [QF], wrong_first_n(QF, 3))
    gap_id = _by_concept(res)[QF]["gap_id"]
    gap = client.get(f"/api/gaps/{gap_id}").json()
    c3 = {k: gap[k] for k in ("gap_id", "concept_id", "concept_name", "level", "independent_score",
                              "confidence", "confidence_gap")}
    assert c3 == {
        "gap_id": gap_id, "concept_id": QF, "concept_name": "The quadratic formula", "level": "learning_gap",
        "independent_score": 40.0, "confidence": 90.0, "confidence_gap": 50.0,
    }


def test_c3_is_private(make_client, db):
    alice, bob = make_client(), make_client()
    _, res = _prove(alice, db, [QF], wrong_first_n(QF, 3))
    gap_id = _by_concept(res)[QF]["gap_id"]
    assert _code(bob.get(f"/api/gaps/{gap_id}")) == "gap_not_found"
    assert _code(bob.post(f"/api/gaps/{gap_id}/retest")) == "gap_not_found"
    assert _code(alice.get("/api/gaps/not-a-uuid")) == "gap_not_found"


def test_get_gap_python_function(client, db):
    _, res = _prove(client, db, [QF], wrong_first_n(QF, 3))
    gap_id = _by_concept(res)[QF]["gap_id"]
    owner = db.scalar(select(LearningGap)).student_id
    data = mastery_service.get_gap(db, owner, gap_id)
    assert data["concept_id"] == QF and data["independent_score"] == 40.0
    assert mastery_service.get_gap(db, str(owner), gap_id)["gap_id"] == gap_id  # str ids work too
    assert mastery_service.get_gap(db, uuid.uuid4(), gap_id) is None  # someone else
    assert mastery_service.get_gap(db, owner, "nope") is None


# ---------------------------------------------------------------------------
# Retest
# ---------------------------------------------------------------------------


def _start_retest(client, gap_id):
    resp = client.post(f"/api/gaps/{gap_id}/retest")
    assert resp.status_code == 200, resp.text
    return resp.json()["session_id"]


def test_retest_uses_unseen_questions(client, db):
    sid, res = _prove(client, db, [QF], wrong_first_n(QF, 3), practice=lambda q: True)
    gap_id = _by_concept(res)[QF]["gap_id"]
    rid = _start_retest(client, gap_id)
    retest_qs = db.scalars(select(Question).where(Question.session_id == uuid.UUID(rid))).all()
    earlier = db.scalars(select(Question).where(Question.session_id == uuid.UUID(sid))).all()
    assert len(retest_qs) == 5 and all(q.phase == "retest" and q.concept_id == QF for q in retest_qs)
    assert {q.fingerprint for q in retest_qs}.isdisjoint(q.fingerprint for q in earlier)
    assert {q.correct_answer for q in retest_qs}.isdisjoint(q.correct_answer for q in earlier)


def test_retest_resumes_instead_of_duplicating(client, db):
    _, res = _prove(client, db, [QF], wrong_first_n(QF, 3))
    gap_id = _by_concept(res)[QF]["gap_id"]
    assert _start_retest(client, gap_id) == _start_retest(client, gap_id)


def test_retest_closes_gap_and_updates_mastery(client, db):
    _, res = _prove(client, db, [QF], wrong_first_n(QF, 3))
    gap_id = _by_concept(res)[QF]["gap_id"]
    rid = _start_retest(client, gap_id)

    assert _code(client.post(f"/api/sessions/{rid}/retest/complete")) == "check_incomplete"
    _answer_all(client, db, rid, wrong_first_n(QF, 1), confidence=80)  # 4 of 5 = 80 %
    out = client.post(f"/api/sessions/{rid}/retest/complete").json()
    assert (out["initial_score"], out["retest_score"], out["improvement"]) == (40.0, 80.0, 40.0)
    assert out["level"] == "cleared" and out["gap"]["status"] == "closed" and out["gap"]["latest_score"] == 80.0

    records = db.scalars(select(MasteryRecord).order_by(MasteryRecord.recorded_at)).all()
    assert [(r.source, r.score, r.level) for r in records] == [
        ("prove", 40.0, "learning_gap"), ("retest", 80.0, "cleared"),
    ]
    # Completing again changes nothing.
    assert client.post(f"/api/sessions/{rid}/retest/complete").json() == out


def test_low_retest_keeps_gap_open_and_allows_another(client, db):
    _, res = _prove(client, db, [QF], wrong_first_n(QF, 3))
    gap_id = _by_concept(res)[QF]["gap_id"]
    first = _start_retest(client, gap_id)
    _answer_all(client, db, first, wrong_first_n(QF, 3))  # 40 % again
    out = client.post(f"/api/sessions/{first}/retest/complete").json()
    assert out["gap"]["status"] == "open" and out["improvement"] == 0.0

    second = _start_retest(client, gap_id)
    assert second != first
    a = {q.fingerprint for q in db.scalars(select(Question).where(Question.session_id == uuid.UUID(first)))}
    b = {q.fingerprint for q in db.scalars(select(Question).where(Question.session_id == uuid.UUID(second)))}
    assert a.isdisjoint(b)


def test_retest_session_cannot_be_used_as_prove(client, db):
    _, res = _prove(client, db, [QF], wrong_first_n(QF, 3))
    rid = _start_retest(client, _by_concept(res)[QF]["gap_id"])
    assert _code(client.post(f"/api/sessions/{rid}/prove/complete")) == "not_a_check"
    assert _code(client.post(f"/api/sessions/{rid}/phase/prove")) == "session_complete"


def test_retest_complete_on_a_normal_session(client, db):
    sid, _ = _prove(client, db, [QF], wrong_first_n(QF, 3))
    assert _code(client.post(f"/api/sessions/{sid}/retest/complete")) == "not_a_retest"


def test_retest_session_shape(client, db):
    _, res = _prove(client, db, [QF], wrong_first_n(QF, 3))
    rid = _start_retest(client, _by_concept(res)[QF]["gap_id"])
    session = db.get(AssessmentSession, uuid.UUID(rid))
    assert session.phase == "retest" and session.concept_ids == [QF]
    q = client.get(f"/api/sessions/{rid}/next-question").json()["question"]
    assert q["phase"] == "retest" and q["total"] == 5
    # Retest answers hide correctness, like PROVE IT.
    client.post(f"/api/questions/{q['question_id']}/confidence", json={"value": 50})
    body = client.post(f"/api/questions/{q['question_id']}/answer", json={"answer": "1"}).json()
    assert body["is_correct"] is None and body["correct_answer"] is None


# ---------------------------------------------------------------------------
# Progress
# ---------------------------------------------------------------------------


def test_progress_before_and_after(client, db):
    _, res = _prove(client, db, [LE, QF], wrong_first_n(QF, 3))
    gap_id = _by_concept(res)[QF]["gap_id"]
    rid = _start_retest(client, gap_id)
    _answer_all(client, db, rid, lambda q: True)
    client.post(f"/api/sessions/{rid}/retest/complete")

    items = {i["concept_id"]: i for i in client.get("/api/progress").json()["items"]}
    assert items[QF] == {
        "concept_id": QF, "concept_name": "The quadratic formula", "before": 40.0, "after": 100.0,
        "improvement": 60.0, "level_now": "cleared", "status": "closed", "gap_id": gap_id,
    }
    assert items[LE]["status"] == "cleared" and items[LE]["after"] is None


def test_progress_is_per_student(make_client, db):
    alice, bob = make_client(), make_client()
    _prove(alice, db, [QF], wrong_first_n(QF, 3))
    assert bob.get("/api/progress").json() == {"items": []}


# ---------------------------------------------------------------------------
# Contract C6
# ---------------------------------------------------------------------------


def test_c6_worked_solution_and_has_attempt(client, db):
    sid = _new(client, [CS])
    client.post(f"/api/sessions/{sid}/phase/practice")
    q = client.get(f"/api/sessions/{sid}/next-question").json()["question"]
    qid = q["question_id"]
    student_id = db.get(AssessmentSession, uuid.UUID(sid)).student_id

    steps = worked_solution(qid)
    assert steps and all(isinstance(s, str) for s in steps)
    assert has_attempt(student_id, qid) is False

    client.post(f"/api/questions/{qid}/confidence", json={"value": 60})
    assert has_attempt(student_id, qid) is False  # confidence alone isn't an attempt
    client.post(f"/api/questions/{qid}/answer", json={"answer": "1"})
    assert has_attempt(student_id, qid) is True
    assert has_attempt(str(student_id), qid) is True
    assert has_attempt(uuid.uuid4(), qid) is False  # someone else
    assert worked_solution("nope") == [] and worked_solution(uuid.uuid4()) == []
