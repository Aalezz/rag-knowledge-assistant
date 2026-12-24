import io

import docx
from reportlab.pdfgen.canvas import Canvas

from app.core.ingestion.chunker import DocumentChunker
from tests.conftest import POLICY


def upload(client, name, data):
    return client.post("/api/v1/ingest", files={"file": (name, data, "application/octet-stream")})


def test_articles_become_separate_labelled_chunks():
    chunks = DocumentChunker(1000, 100).chunk([(1, POLICY)], "policy.txt", "doc")
    assert [c.article for c in chunks] == ["", "المادة الأولى", "المادة الثانية", "المادة الثالثة"]


def test_mention_of_an_article_inside_a_sentence_is_not_a_heading():
    chunks = DocumentChunker(1000, 100).chunk([(1, "تطبق أحكام المادة الثانية على الجميع.")], "a", "doc")
    assert [c.article for c in chunks] == [""]


def test_article_continues_on_the_next_page():
    chunks = DocumentChunker(1000, 100).chunk([(1, "Article 5: starts here"), (2, "and ends here")], "a", "doc")
    assert [(c.page, c.article) for c in chunks] == [(1, "Article 5"), (2, "Article 5")]


def test_pdf_keeps_page_numbers(client):
    buffer = io.BytesIO()
    canvas = Canvas(buffer)
    canvas.drawString(72, 720, "Parking permits cost forty riyals.")
    canvas.showPage()
    canvas.drawString(72, 720, "Badges are renewed every January.")
    canvas.save()
    assert upload(client, "handbook.pdf", buffer.getvalue()).json()["chunks_indexed"] == 2
    found = client.app.state.retriever.search("when are badges renewed", 1)[0]
    assert (found.source, found.page) == ("handbook.pdf", 2)


def test_docx_paragraphs_and_tables(client):
    document, buffer = docx.Document(), io.BytesIO()
    document.add_paragraph("Travel policy")
    document.add_table(rows=1, cols=2).rows[0].cells[1].text = "per diem 300"
    document.save(buffer)
    assert upload(client, "travel.docx", buffer.getvalue()).status_code == 200
    assert "per diem" in client.app.state.retriever.search("per diem", 1)[0].text


def test_same_file_twice_is_indexed_once(client, policy):
    again = upload(client, "copy.txt", POLICY.encode()).json()
    assert again["already_indexed"] and again["document_id"] == policy["document_id"]
    assert len(client.get("/api/v1/documents").json()) == 1


def test_bad_uploads_are_rejected_with_a_reason(client):
    assert upload(client, "a.exe", b"x").status_code == 415
    assert upload(client, "a.txt", b"x" * (1024 * 1024 + 1)).status_code == 413
    assert upload(client, "a.txt", b"   ").status_code == 422
    assert upload(client, "a.pdf", b"not a pdf").status_code == 422


def test_deleted_document_is_no_longer_found(client, policy):
    assert client.app.state.retriever.search("فترة التجربة", 3)
    assert client.delete(f"/api/v1/documents/{policy['document_id']}").json()["chunks_removed"] == 4
    assert client.app.state.retriever.search("فترة التجربة", 3) == []
    assert client.delete(f"/api/v1/documents/{policy['document_id']}").status_code == 404
