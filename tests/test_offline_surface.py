import pytest

from padc_evidence_lab.evidence_store import EvidenceStore
from padc_evidence_lab.guards import validate_evidence_assessment
from padc_evidence_lab.schema import (
    AssessmentStage,
    EpistemicStatus,
    EvidenceAssessmentProposal,
    SurfaceType,
)
from padc_evidence_lab.trusted_ingest import load_pages, parse_expected_pages


@pytest.mark.parametrize("extra_page", [False, True], ids=["sparse-match", "extra-page"])
def test_trusted_sparse_labels_require_exact_surface(tmp_path, extra_page):
    pages_path = tmp_path / "pages.json"
    pages_path.write_text('{"12": "Last page.", "1": "First page."}', encoding="utf-8")
    pages = load_pages(pages_path)
    if extra_page:
        pages[7] = "Unexpected page."
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    source = store.ingest_source(
        item_id="SYNTHETIC",
        title="Synthetic sparse labels",
        pages=pages,
        expected_page_numbers=parse_expected_pages("12,1"),
        excluded_modalities=[" images ", "TABLE_STRUCTURE"],
    )
    manifest = source.extraction_manifest
    assert manifest is not None
    assert manifest.surface_type == SurfaceType.PAGE_INDEXED_TEXT
    assert manifest.expected_page_numbers == [1, 12]
    assert manifest.expected_page_count == 2
    assert manifest.extracted_page_numbers == sorted(pages)
    assert manifest.missing_page_numbers == []
    assert manifest.unexpected_page_numbers == ([7] if extra_page else [])
    assert manifest.excluded_modalities == ["IMAGES", "TABLE_STRUCTURE"]
    assert manifest.declared_text_surface_complete is not extra_page
    assert manifest.extraction_complete is not extra_page

    store = EvidenceStore(path)
    assert store.current_source(source.item_id) == source
    proposal = EvidenceAssessmentProposal(
        item_id=source.item_id,
        claim="A quartz marker is present.",
        proposed_status=EpistemicStatus.NOT_SUPPORTED,
    )
    review = store.run_document_review(item_id=source.item_id, claim=proposal.claim)
    assert review is not None
    assert review.expected_page_numbers == [1, 12]
    assert review.pages_examined == sorted(pages)
    assert review.extraction_manifest_hash == manifest.extraction_manifest_hash
    assert review.protocol_complete is not extra_page
    result = validate_evidence_assessment(proposal, store)
    assert result.structurally_admissible is not extra_page
    if extra_page:
        assert result.guard_triggered == "INCOMPLETE_OR_MISSING_DOCUMENT_REVIEW"
        assert result.supporting_artifact_ids == []
    else:
        assert result.assessment_stage == AssessmentStage.ADMISSIBLE
        assert result.supporting_artifact_ids == [review.review_id]


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ("[]", "pages JSON must be an object"),
        ('{"0": "Synthetic text"}', "Invalid page number: 0"),
        ('{"1": " \\t"}', "Page 1 must contain non-empty text"),
        ('{"1": 42}', "Page 1 must contain non-empty text"),
    ],
    ids=["non-object", "zero-label", "blank-page", "non-text"],
)
def test_malformed_page_inputs_rejected_by_trusted_loader(tmp_path, payload, message):
    pages_path = tmp_path / "pages.json"
    pages_path.write_text(payload, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_pages(pages_path)


def test_empty_page_map_cannot_create_declared_surface(tmp_path):
    pages_path = tmp_path / "pages.json"
    pages_path.write_text("{}", encoding="utf-8")
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    with pytest.raises(ValueError, match="at least one non-empty page"):
        store.ingest_source(
            item_id="SYNTHETIC",
            title="Empty",
            pages=load_pages(pages_path),
            expected_page_count=1,
        )
    assert store.current_source("SYNTHETIC") is None
    assert not path.exists()


def test_semantic_declaration_changes_contract_not_execution(tmp_path):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    store.ingest_source(
        item_id="SYNTHETIC",
        title="Synthetic",
        pages={1: "A quartz marker.", 3: "A basalt marker."},
        expected_page_numbers=[1, 3],
    )
    item_and_claim = {"item_id": "SYNTHETIC", "claim": "Quartz occurs."}
    original = store.run_document_review(**item_and_claim)
    declared = store.run_document_review(**item_and_claim, semantic_queries=["basalt"])
    lexical = store.run_document_review(
        **item_and_claim, semantic_queries=["basalt"], search_terms=["basalt"]
    )
    assert original is not None and declared is not None and lexical is not None
    (quartz_id,) = original.matched_evidence_ids
    (basalt,) = store.find_evidence("SYNTHETIC", "basalt")
    assert declared.matched_evidence_ids == [quartz_id]
    assert set(lexical.matched_evidence_ids) == {quartz_id, basalt.evidence_id}
    assert declared.review_contract_hash != original.review_contract_hash
    assert lexical.review_contract_hash != declared.review_contract_hash
    assert declared.executed_review_trace_hash == original.executed_review_trace_hash
    assert lexical.executed_review_trace_hash != declared.executed_review_trace_hash
    assert original.declared_semantic_queries_not_executed == []
    assert declared.declared_semantic_queries_not_executed == ["basalt"]
    assert lexical.declared_semantic_queries_not_executed == ["basalt"]

    reloaded = EvidenceStore(path)
    for review in (original, declared, lexical):
        assert review.pages_examined == [1, 3]
        assert review.semantic_search_executed is False
        assert review.semantic_search_adapter is None
        assert review.protocol_complete is True
        assert reloaded.get_review(review.review_id) == review
