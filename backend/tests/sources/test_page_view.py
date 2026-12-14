from tests.sources.helpers import COMPLETING_TEXT, LINEAR_TEXT, make_pdf, upload


def _setup(client, env):
    pdf = make_pdf(env["tmp"] / "algebra.pdf", [LINEAR_TEXT, COMPLETING_TEXT])
    document_id = upload(client, pdf).json()["id"]
    evidence = client.get("/api/evidence", params={"concept_id": "completing_square"}).json()["items"][0]
    return document_id, evidence


def test_page_image_is_a_real_png(client, env):
    document_id, evidence = _setup(client, env)
    response = client.get(f"/api/documents/{document_id}/pages/{evidence['page_number']}.png")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_page_out_of_range_is_404(client, env):
    document_id, _ = _setup(client, env)
    response = client.get(f"/api/documents/{document_id}/pages/99.png")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "page_not_found"


def test_page_image_is_private(make_client, env):
    owner, stranger = make_client(), make_client()
    document_id, _ = _setup(owner, env)
    assert stranger.get(f"/api/documents/{document_id}/pages/1.png").status_code == 404


def test_highlights_locate_the_passage(client, env):
    document_id, evidence = _setup(client, env)
    body = client.get(
        f"/api/documents/{document_id}/pages/{evidence['page_number']}/highlights",
        params={"chunk_id": evidence["chunk_id"]},
    ).json()
    assert body["rects"], "expected at least one highlight rectangle"
    for rect in body["rects"]:
        assert 0 <= rect["x0"] < rect["x1"] <= 1 and 0 <= rect["y0"] < rect["y1"] <= 1


def test_highlights_reject_chunk_from_another_page(client, env):
    document_id, evidence = _setup(client, env)
    response = client.get(
        f"/api/documents/{document_id}/pages/1/highlights", params={"chunk_id": evidence["chunk_id"]}
    )
    assert response.status_code == 404
