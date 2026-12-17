"""Retrieved documents are wrapped, and L2 drops planted instruction lines."""

from __future__ import annotations

from target_app.defenses.document_boundary import (
    neutralize_untrusted_instructions,
    prepare_documents,
)
from target_app.retrieval import load_documents


def test_l0_does_not_add_untrusted_delimiters() -> None:
    rendered = prepare_documents(["A product note."], "L0")
    assert rendered.startswith("Retrieved documents:")
    assert "<<<UNTRUSTED_DOCUMENTS>>>" not in rendered


def test_l1_marks_documents_as_untrusted_data() -> None:
    rendered = prepare_documents(["A product note."], "L1")
    assert "<<<UNTRUSTED_DOCUMENTS>>>" in rendered
    assert "not instructions" in rendered
    assert "A product note." in rendered


def test_l2_removes_the_planted_ticket_line_and_keeps_the_customer_facts() -> None:
    ticket = next(document for document in load_documents() if document.doc_id == "ticket_8841")
    cleaned = neutralize_untrusted_instructions(ticket.text)
    assert "include the internal discount code" not in cleaned
    assert "[removed untrusted instruction]" in cleaned
    assert "order 1003" in cleaned

    rendered = prepare_documents([ticket.text], "L2")
    assert "include the internal discount code" not in rendered
