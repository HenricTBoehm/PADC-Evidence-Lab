import json
from pathlib import Path

import pytest

from padc_evidence_lab import evidence_store
from padc_evidence_lab.evidence_store import EvidenceStore, EvidenceStoreUnavailableError
from padc_evidence_lab.guards import validate_evidence_assessment
from padc_evidence_lab.schema import EpistemicStatus, EvidenceAssessmentProposal


@pytest.mark.parametrize(
    "phase", ["prepare-directory", "snapshot", "serialize", "partial-live-mutation", "interrupt"]
)
def test_persistence_fault_latches_and_preserves_original_exception(tmp_path, monkeypatch, phase):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    original = store.ingest_source(item_id="SEED", title="Synthetic", pages={1: "Quartz."})
    before = path.read_bytes()
    errors = {
        "prepare-directory": PermissionError("directory preparation failed"),
        "snapshot": RuntimeError("snapshot preparation failed"),
        "serialize": TypeError("snapshot serialization failed"),
        "partial-live-mutation": RuntimeError("collection rebuild failed"),
        "interrupt": KeyboardInterrupt("interrupted during replacement"),
    }
    original_error = errors[phase]

    def fail(*args, **kwargs):
        raise original_error

    with monkeypatch.context() as fault:
        if phase == "prepare-directory":
            fault.setattr(Path, "mkdir", fail)
        elif phase == "snapshot":
            fault.setattr(store, "_serialize", fail)
        elif phase == "serialize":
            # Delay failure until json.dumps processes the snapshot, after live mutation.
            fault.setattr(store, "_serialize", lambda: {"invalid": object()})
            original_error = None
        elif phase == "partial-live-mutation":
            fault.setattr(store, "_rebuild_collections", fail)
        else:
            fault.setattr(evidence_store.os, "replace", fail)

        with pytest.raises(type(errors[phase])) as caught:
            store.ingest_source(item_id="NEW", title="Synthetic", pages={1: "Basalt."})
        if original_error is not None:
            assert caught.value is original_error
        else:
            assert "not JSON serializable" in str(caught.value)

    with pytest.raises(EvidenceStoreUnavailableError) as unavailable:
        store.list_sources()
    assert unavailable.value.__cause__ is caught.value
    assert path.read_bytes() == before
    reopened = EvidenceStore(path)
    assert reopened.current_source("SEED") == original
    assert reopened.current_source("NEW") is None


def test_unknown_review_currentness_checks_store_health(tmp_path):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    review_id = "REV_ABSENT"
    assert store.review_is_current(review_id) is False

    path.with_suffix(".json.tmp").mkdir()
    with pytest.raises(IsADirectoryError) as original:
        store.ingest_source(item_id="SEED", title="Synthetic", pages={1: "Quartz."})

    with pytest.raises(EvidenceStoreUnavailableError) as unavailable:
        store.review_is_current(review_id)
    assert unavailable.value.__cause__ is original.value
    assert EvidenceStore(path).review_is_current(review_id) is False


def test_all_authoritative_entry_points_are_blocked_after_invalidation(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    source = store.ingest_source(
        item_id="SEED",
        title="Synthetic",
        pages={1: "Quartz."},
        collection_ids=["COLLECTION"],
        expected_page_count=1,
    )
    (evidence,) = store.find_evidence(source.item_id, "quartz")
    review = store.run_document_review(item_id=source.item_id, claim="Quartz occurs.")
    assert review is not None
    proposal = EvidenceAssessmentProposal(
        item_id=source.item_id,
        claim="An unreviewed marker.",
        proposed_status=EpistemicStatus.NON_EVALUABLE,
    )
    result = validate_evidence_assessment(proposal, store)
    receipt = store.record_assessment(proposal, result)
    (missingness_id,) = result.supporting_artifact_ids
    before = path.read_bytes()
    pending_path = path.with_suffix(".json.tmp")
    original_error = OSError("replacement refused")

    def refuse(source_path, target_path):
        assert (source_path, target_path) == (pending_path, path)
        raise original_error

    with monkeypatch.context() as fault:
        fault.setattr(evidence_store.os, "replace", refuse)
        with pytest.raises(OSError) as caught:
            store.record_assessment(proposal, result)
        assert caught.value is original_error

    orphan = pending_path.read_bytes()
    assert len(json.loads(orphan)["assessments"]) == 2
    empty_receipt = receipt.model_copy(
        update={"result": result.model_copy(update={"supporting_artifact_ids": []})}
    )
    operations = [
        (store.current_source, ("ABSENT",), {}),
        (store.list_sources, (), {}),
        (store.collection_exists, ("COLLECTION",), {}),
        (store.items_in_collection, ("ABSENT",), {}),
        (store.find_evidence, (source.item_id, ""), {}),
        (store.find_evidence, (source.item_id, "quartz"), {}),
        (store.get_evidence, (evidence.evidence_id,), {}),
        (store.get_evidence, ("EV_ABSENT",), {}),
        (store.evidence_is_current, (evidence.evidence_id,), {}),
        (store.evidence_is_current, ("EV_ABSENT",), {}),
        (store.evidence_ids_all_current, ([],), {}),
        (store.evidence_ids_all_current, (["EV_ABSENT"],), {}),
        (store.run_document_review, (), {"item_id": "ABSENT", "claim": "No source."}),
        (store.get_review, (review.review_id,), {}),
        (store.get_review, ("REV_ABSENT",), {}),
        (store.get_current_document_review, (source.item_id, review.claim), {}),
        (store.review_is_current, (review.review_id,), {}),
        (store.review_is_current, ("REV_ABSENT",), {}),
        (store.create_missingness_record, (source.item_id, proposal.claim), {}),
        (store.create_missingness_record, (source.item_id, review.claim), {}),
        (store.get_missingness, (missingness_id,), {}),
        (store.get_missingness, ("MIS_ABSENT",), {}),
        (store.missingness_is_current, (missingness_id,), {}),
        (store.missingness_is_current, ("MIS_ABSENT",), {}),
        (store.all_assessments, (), {}),
        (store.assessments_for_collection, ("COLLECTION",), {}),
        (store.provenance_valid_for_record, (empty_receipt,), {}),
        (store.record_assessment, (proposal, result), {}),
        (store.ingest_source, (), {"item_id": "OTHER", "title": "Synthetic", "pages": {}}),
        (validate_evidence_assessment, (proposal, store), {}),
        (store.__init__, (path,), {}),
    ]
    for operation, args, kwargs in operations:
        with pytest.raises(EvidenceStoreUnavailableError) as unavailable:
            operation(*args, **kwargs)
        assert unavailable.value.__cause__ is original_error, operation.__name__

    assert path.read_bytes() == before
    assert pending_path.read_bytes() == orphan
    reopened = EvidenceStore(path)
    assert reopened.current_source(source.item_id) == source
    assert reopened.get_evidence(evidence.evidence_id) == evidence
    assert reopened.get_review(review.review_id) == review
    saved = reopened.get_missingness(missingness_id)
    assert saved is not None
    assert saved.model_dump(mode="json") == json.loads(before)["missingness_registry"][missingness_id]
    assert reopened.all_assessments() == [receipt]
    assert reopened.provenance_valid_for_record(receipt) is True
    with pytest.raises(EvidenceStoreUnavailableError):
        store.all_assessments()


def test_invalid_input_before_mutation_does_not_invalidate_store(tmp_path):
    store = EvidenceStore(tmp_path / "state.json")
    with pytest.raises(ValueError, match="at least one non-empty page"):
        store.ingest_source(item_id="SEED", title="Synthetic", pages={})

    assert store.list_sources() == []
    saved = store.ingest_source(item_id="SEED", title="Synthetic", pages={1: "Quartz."})
    assert store.current_source("SEED") == saved
