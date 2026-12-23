import pytest

from padc_evidence_lab.evidence_store import EvidenceStore
from padc_evidence_lab.guards import validate_evidence_assessment
from padc_evidence_lab.schema import (
    AssessmentStage,
    EpistemicStatus,
    EvidenceAssessmentProposal,
)


@pytest.mark.parametrize(
    ("invalid_origin", "guard"),
    [
        ("other-item", "ITEM_ID_MISMATCH"),
        ("old-revision", "STALE_OR_INVALID_EVIDENCE"),
    ],
)
def test_mixed_evidence_cannot_borrow_authority(tmp_path, invalid_origin, guard):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    for item_id in ("TARGET", "OTHER"):
        store.ingest_source(item_id=item_id, title=item_id, pages={1: "Quartz marker."})
    old = store.find_evidence("TARGET", "quartz")[0]
    other = store.find_evidence("OTHER", "quartz")[0]
    # Identical text and locator do not make evidence transferable across revisions.
    store.ingest_source(item_id="TARGET", title="TARGET", pages={1: "Quartz marker."})
    current = store.find_evidence("TARGET", "quartz")[0]
    assert current.source_text_hash == old.source_text_hash == other.source_text_hash
    assert len({current.evidence_id, old.evidence_id, other.evidence_id}) == 3

    store = EvidenceStore(path)
    assert store.evidence_is_current(current.evidence_id)
    assert store.evidence_is_current(other.evidence_id)
    assert not store.evidence_is_current(old.evidence_id)
    invalid = {"other-item": other, "old-revision": old}[invalid_origin]
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET",
        claim="The marker is present.",
        proposed_status=EpistemicStatus.SUPPORTED,
        evidence_ids=[current.evidence_id, invalid.evidence_id],
    )
    result = validate_evidence_assessment(proposal, store)
    assert result.assessment_stage == AssessmentStage.REJECTED
    assert result.structurally_admissible is False
    assert result.guard_triggered == guard
    assert result.supporting_artifact_ids == []
    record = store.record_assessment(proposal, result)
    (saved,) = EvidenceStore(path).all_assessments()
    assert saved == record
    assert saved.proposal.evidence_ids == [current.evidence_id, invalid.evidence_id]


def test_blank_conditions_do_not_qualify_for_partial_support(tmp_path):
    store = EvidenceStore(tmp_path / "state.json")
    store.ingest_source(item_id="TARGET", title="Synthetic", pages={1: "Quartz marker."})
    evidence = store.find_evidence("TARGET", "quartz")[0]
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET",
        claim="The marker is present.",
        proposed_status=EpistemicStatus.PARTIALLY_SUPPORTED,
        evidence_ids=[evidence.evidence_id],
        conditions=[" ", "\t\n"],
    )
    result = validate_evidence_assessment(proposal, store)
    assert result.assessment_stage == AssessmentStage.REJECTED
    assert result.structurally_admissible is False
    assert result.guard_triggered == "MISSING_CONDITIONS"
    assert result.conditions == []


@pytest.mark.parametrize(
    ("status", "expected_page_count"),
    [(EpistemicStatus.NOT_SUPPORTED, 1), (EpistemicStatus.NON_EVALUABLE, 2)],
    ids=["NS", "NE"],
)
def test_exact_historical_binding_survives_reload(tmp_path, status, expected_page_count):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET", claim="An unobserved marker exists.", proposed_status=status
    )

    records = []
    artifacts = []
    for text in ("First synthetic revision.", "Second synthetic revision."):
        source = store.ingest_source(
            item_id=proposal.item_id,
            title="Synthetic",
            pages={1: text},
            expected_page_count=expected_page_count,
        )
        if status == EpistemicStatus.NOT_SUPPORTED:
            review = store.run_document_review(item_id=proposal.item_id, claim=proposal.claim)
            assert review is not None
            assert review.protocol_complete is True
        result = validate_evidence_assessment(proposal, store)
        assert result.assessment_stage == AssessmentStage.ADMISSIBLE
        assert result.structurally_admissible is True
        (artifact_id,) = result.supporting_artifact_ids
        if status == EpistemicStatus.NOT_SUPPORTED:
            assert artifact_id == review.review_id
            artifact = store.get_review(artifact_id)
        else:
            artifact = store.get_missingness(artifact_id)
        assert artifact is not None
        assert artifact.source_id == source.source_id
        artifacts.append((artifact_id, artifact.model_dump(mode="json")))
        record = store.record_assessment(proposal, result)
        assert store.provenance_valid_for_record(record) is True
        records.append(record)
        store = EvidenceStore(path)

    assert artifacts[0][0] != artifacts[1][0]
    assert [r.model_dump(mode="json") for r in store.all_assessments()] == [
        r.model_dump(mode="json") for r in records
    ]
    historical, current = store.all_assessments()
    assert store.provenance_valid_for_record(historical) is False
    assert store.provenance_valid_for_record(current) is True
    get_artifact = (
        store.get_review if status == EpistemicStatus.NOT_SUPPORTED else store.get_missingness
    )
    for artifact_id, original in artifacts:
        restored = get_artifact(artifact_id)
        assert restored is not None
        assert restored.model_dump(mode="json") == original


def test_missingness_identity_preserves_original_timestamp_across_reload(tmp_path):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    store.ingest_source(
        item_id="TARGET", title="Synthetic", pages={1: "Page one."}, expected_page_count=2
    )
    first = store.create_missingness_record("TARGET", " Cafe\u0301\t marker ")
    assert first is not None
    original = first.model_dump(mode="json")
    assert original["claim"] == "Café marker"

    reloaded = EvidenceStore(path)
    # A distinct claim must get a new identity despite having the same reason codes.
    distinct = reloaded.create_missingness_record("TARGET", "Café markers")
    assert distinct is not None
    assert distinct.reason_codes == first.reason_codes
    assert distinct.claim_hash != first.claim_hash
    assert distinct.missingness_id != first.missingness_id

    repeated = reloaded.create_missingness_record("TARGET", "Café marker")
    assert repeated is not None
    assert repeated.model_dump(mode="json") == original
    saved = EvidenceStore(path).get_missingness(first.missingness_id)
    assert saved is not None
    assert saved.model_dump(mode="json") == original
