from app.llm.gemini import set_llm
from app.llm.prompts import strip_citations
from app.remediation.service import FALLBACK_EXPLANATION
from tests.sources.helpers import COMPLETING_TEXT, LINEAR_TEXT, QUADRATIC_TEXT, FakeLLM, make_gap, make_pdf, upload


def _upload_algebra(client, env, labels_start=None):
    pdf = make_pdf(
        env["tmp"] / "algebra.pdf",
        [LINEAR_TEXT, COMPLETING_TEXT, QUADRATIC_TEXT],
        toc=[[1, "Chapter 9 Quadratics", 2], [2, "9.3 Completing the Square", 2]],
        labels_start=labels_start,
    )
    response = upload(client, pdf)
    assert client.get(f"/api/documents/{response.json()['id']}").json()["status"] == "ready"
    return response.json()["id"]


# ---------- C2 evidence ----------

def test_evidence_returns_the_right_page_with_real_metadata(client, env):
    document_id = _upload_algebra(client, env, labels_start=412)
    body = client.get("/api/evidence", params={"concept_id": "completing_square"}).json()
    assert body["status"] == "found"
    top = body["items"][0]
    assert top["document_id"] == document_id
    assert top["page_number"] == 2
    assert top["page_label"] == "413"
    assert top["page_display"] == "p. 413"
    assert top["chapter"] == "Chapter 9 Quadratics"
    assert top["section"] == "9.3 Completing the Square"
    assert "perfect square trinomial" in top["passage"]
    assert top["concept_filter_relaxed"] is False


def test_evidence_without_labels_uses_pdf_page_numbers(client, env):
    _upload_algebra(client, env)
    top = client.get("/api/evidence", params={"concept_id": "quadratic_formula"}).json()["items"][0]
    assert top["page_number"] == 3 and top["page_label"] is None
    assert top["page_display"] == "PDF page 3"


def test_no_documents_means_no_reliable_source(client, env):
    body = client.get("/api/evidence", params={"concept_id": "completing_square"}).json()
    assert body == {"concept_id": "completing_square", "status": "no_reliable_source", "items": []}


def test_evidence_is_private_to_each_student(make_client, env):
    owner, stranger = make_client(), make_client()
    _upload_algebra(owner, env)
    body = stranger.get("/api/evidence", params={"concept_id": "completing_square"}).json()
    assert body["status"] == "no_reliable_source"


def test_passages_tagged_with_other_concepts_are_never_offered(client, env):
    pdf = make_pdf(env["tmp"] / "partial.pdf", [LINEAR_TEXT, QUADRATIC_TEXT])
    upload(client, pdf)
    body = client.get("/api/evidence", params={"concept_id": "completing_square"}).json()
    assert body["status"] == "no_reliable_source"


def test_unknown_concept_is_a_clear_error(client, env):
    response = client.get("/api/evidence", params={"concept_id": "trigonometry"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "unknown_concept"


def test_irrelevant_material_gives_no_reliable_source(client, env, monkeypatch):
    monkeypatch.setattr(env["settings"], "similarity_min", 0.6)
    pdf = make_pdf(env["tmp"] / "history.pdf", ["The French Revolution began in 1789 in Paris with the storming of the Bastille."])
    upload(client, pdf)
    body = client.get("/api/evidence", params={"concept_id": "completing_square"}).json()
    assert body["status"] == "no_reliable_source" and body["items"] == []


# ---------- C4 remediation ----------

def test_remediation_is_grounded_and_cached(client, env):
    _upload_algebra(client, env)
    gap_id = make_gap(client, "completing_square")
    first = client.post("/api/remediation", json={"gap_id": gap_id}).json()
    assert first["gap_id"] == gap_id
    assert first["status"] == "found"
    assert first["concept_id"] == "completing_square"
    assert first["evidence"]["page_number"] == 2
    assert "Completing the square" in first["why_selected"]
    assert first["explanation_source"] == "gemini"

    second = client.post("/api/remediation", json={"gap_id": gap_id}).json()
    assert second["explanation_source"] == "cache"
    assert second["explanation"] == first["explanation"]
    assert env["llm"].calls == 1


def test_remediation_falls_back_when_gemini_fails(client, env):
    _upload_algebra(client, env)
    set_llm(FakeLLM(fail=True))
    body = client.post("/api/remediation", json={"gap_id": make_gap(client, "completing_square")}).json()
    assert body["explanation_source"] == "fallback"
    assert body["explanation"] == FALLBACK_EXPLANATION
    assert body["evidence"]["page_number"] == 2  # the real passage is still shown


def test_remediation_drops_generated_page_references(client, env):
    _upload_algebra(client, env)
    set_llm(FakeLLM(reply="Add the square of half the coefficient of x to both sides. See page 45 for more examples."))
    body = client.post("/api/remediation", json={"gap_id": make_gap(client, "completing_square")}).json()
    assert "45" not in body["explanation"]
    assert body["explanation"].startswith("Add the square of half")


def test_remediation_without_material_is_honest(client, env):
    body = client.post("/api/remediation", json={"gap_id": make_gap(client, "completing_square")}).json()
    assert body["status"] == "no_reliable_source"
    assert body["evidence"] is None and body["explanation"] is None


def test_unknown_gap_is_404(client, env):
    response = client.post("/api/remediation", json={"gap_id": "does-not-exist"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "gap_not_found"


def test_another_students_gap_is_404(make_client, env):
    owner, stranger = make_client(), make_client()
    _upload_algebra(owner, env)
    gap_id = make_gap(owner, "completing_square")
    assert owner.post("/api/remediation", json={"gap_id": gap_id}).status_code == 200
    response = stranger.post("/api/remediation", json={"gap_id": gap_id})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "gap_not_found"


def test_strip_citations():
    text = "Halve the coefficient. Square it, as on p. 12. Then add it to both sides. Chapter 9 explains more."
    assert strip_citations(text) == "Halve the coefficient. Then add it to both sides."
