"""Fail-closed regressions derived from the eight EL-PERSIST-01 fault scenarios."""

import json
from contextlib import contextmanager

import pytest

from padc_evidence_lab import evidence_store
from padc_evidence_lab.evidence_store import EvidenceStore, EvidenceStoreUnavailableError
from padc_evidence_lab.guards import validate_evidence_assessment
from padc_evidence_lab.schema import (
    AssessmentStage,
    EpistemicStatus,
    EvidenceAssessmentProposal,
)


@contextmanager
def interrupt_replace(monkeypatch, path, *, allow_writes=0, after_replace=False):
    """Withhold acknowledgment at replacement, optionally after the real replace."""
    pending_path = path.with_suffix(path.suffix + ".tmp")
    replace = evidence_store.os.replace

    def interrupt(source, destination):
        nonlocal allow_writes
        assert (source, destination) == (pending_path, path)
        if allow_writes:
            allow_writes -= 1
            replace(source, destination)
            return
        if after_replace:
            replace(source, destination)
        raise OSError("injected replacement boundary")

    with monkeypatch.context() as fault:
        fault.setattr(evidence_store.os, "replace", interrupt)
        yield pending_path


@pytest.fixture
def persistent_store(tmp_path):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    store.ingest_source(
        item_id="TARGET",
        title="Synthetic",
        pages={1: "Quartz marker."},
        collection_ids=["ORIGINAL"],
        expected_page_count=1,
    )
    return store, path


def test_failed_ingest_leaves_committed_assessment_and_provenance_intact(
    persistent_store, monkeypatch
):
    live, path = persistent_store
    (evidence,) = live.find_evidence("TARGET", "quartz")
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET",
        claim="Quartz occurs.",
        proposed_status=EpistemicStatus.SUPPORTED,
        evidence_ids=[evidence.evidence_id],
    )
    accepted = live.record_assessment(proposal, validate_evidence_assessment(proposal, live))
    assert accepted.result.structurally_admissible is True
    assert live.provenance_valid_for_record(accepted) is True
    before = path.read_bytes()

    with interrupt_replace(monkeypatch, path):
        with pytest.raises(OSError, match="injected replacement boundary"):
            live.ingest_source(
                item_id="TARGET",
                title="Synthetic revision",
                pages={1: "Basalt marker."},
                collection_ids=["NEW"],
                expected_page_count=1,
            )

    reopened = EvidenceStore(path)
    assert path.read_bytes() == before
    with pytest.raises(EvidenceStoreUnavailableError):
        live.items_in_collection("NEW")
    with pytest.raises(EvidenceStoreUnavailableError):
        live.provenance_valid_for_record(accepted)
    with pytest.raises(EvidenceStoreUnavailableError):
        validate_evidence_assessment(proposal, live)
    assert reopened.items_in_collection("ORIGINAL") == {"TARGET"}
    assert reopened.items_in_collection("NEW") == set()
    assert reopened.get_evidence(evidence.evidence_id) == evidence
    assert reopened.all_assessments() == [accepted]
    assert reopened.provenance_valid_for_record(accepted) is True
    assert validate_evidence_assessment(proposal, reopened).structurally_admissible is True


def test_failed_evidence_write_cannot_supply_a_live_guard(
    persistent_store, monkeypatch
):
    live, path = persistent_store
    before = path.read_bytes()
    with interrupt_replace(monkeypatch, path) as pending_path:
        with pytest.raises(OSError, match="injected replacement boundary"):
            live.find_evidence("TARGET", "quartz")

    # Inspect the test candidate locally: the failed call itself returned no evidence ID.
    candidate = json.loads(pending_path.read_text(encoding="utf-8"))
    (evidence_id,) = candidate["evidence_registry"]
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET",
        claim="Quartz occurs.",
        proposed_status=EpistemicStatus.SUPPORTED,
        evidence_ids=[evidence_id],
    )
    with pytest.raises(EvidenceStoreUnavailableError):
        live.get_evidence(evidence_id)
    with pytest.raises(EvidenceStoreUnavailableError):
        validate_evidence_assessment(proposal, live)
    reopened = EvidenceStore(path)
    assert reopened.get_evidence(evidence_id) is None
    assert validate_evidence_assessment(proposal, reopened).guard_triggered == "UNKNOWN_EVIDENCE_ID"
    assert path.read_bytes() == before


def test_failed_review_preserves_earlier_evidence_write_without_serving_a_review(
    persistent_store, monkeypatch
):
    live, path = persistent_store
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET", claim="Quartz occurs.", proposed_status=EpistemicStatus.NOT_SUPPORTED
    )
    # The quartz lookup writes its evidence before the review's final write.
    with interrupt_replace(monkeypatch, path, allow_writes=1) as pending_path:
        with pytest.raises(OSError, match="injected replacement boundary"):
            live.run_document_review(item_id=proposal.item_id, claim=proposal.claim)

    candidate = json.loads(pending_path.read_text(encoding="utf-8"))
    (review,) = candidate["review_registry"].values()
    assert review["protocol_complete"] is True
    (evidence_id,) = review["matched_evidence_ids"]
    with pytest.raises(EvidenceStoreUnavailableError):
        live.get_current_document_review(proposal.item_id, proposal.claim)
    with pytest.raises(EvidenceStoreUnavailableError):
        validate_evidence_assessment(proposal, live)
    reopened = EvidenceStore(path)
    assert reopened.evidence_is_current(evidence_id) is True
    saved = reopened.get_evidence(evidence_id)
    assert saved is not None
    assert saved.model_dump(mode="json") == candidate["evidence_registry"][evidence_id]
    assert reopened.get_review(review["review_id"]) is None
    assert (
        validate_evidence_assessment(proposal, reopened).guard_triggered
        == "INCOMPLETE_OR_MISSING_DOCUMENT_REVIEW"
    )


@pytest.mark.parametrize("fail_during", ["missingness", "assessment"])
def test_failed_ne_submission_preserves_only_successful_intermediate_writes(
    persistent_store, monkeypatch, fail_during
):
    live, path = persistent_store
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET", claim="An unreviewed marker.", proposed_status=EpistemicStatus.NON_EVALUABLE
    )
    # Mirrors the server's validate-then-record sequence without importing the server.
    with interrupt_replace(
        monkeypatch, path, allow_writes=int(fail_during == "assessment")
    ) as pending_path:
        with pytest.raises(OSError, match="injected replacement boundary"):
            result = validate_evidence_assessment(proposal, live)
            live.record_assessment(proposal, result)

    candidate = json.loads(pending_path.read_text(encoding="utf-8"))
    (missingness_id,) = candidate["missingness_registry"]
    with pytest.raises(EvidenceStoreUnavailableError):
        validate_evidence_assessment(proposal, live)
    with pytest.raises(EvidenceStoreUnavailableError):
        live.create_missingness_record(proposal.item_id, proposal.claim)
    with pytest.raises(EvidenceStoreUnavailableError):
        live.all_assessments()

    reopened = EvidenceStore(path)
    assert reopened.all_assessments() == []
    if fail_during == "missingness":
        assert candidate["assessments"] == []
        assert reopened.get_missingness(missingness_id) is None
        assert reopened.missingness_is_current(missingness_id) is False
    else:
        (unacknowledged,) = candidate["assessments"]
        assert unacknowledged["result"]["supporting_artifact_ids"] == [missingness_id]
        assert unacknowledged["result"]["structurally_admissible"] is True
        artifact = reopened.get_missingness(missingness_id)
        assert artifact is not None
        assert artifact.model_dump(mode="json") == candidate["missingness_registry"][missingness_id]
        assert reopened.create_missingness_record(proposal.item_id, proposal.claim) == artifact
        assert reopened.missingness_is_current(missingness_id) is True


@pytest.mark.parametrize("after_replace", [False, True], ids=["replace-refused", "ack-lost"])
def test_assessment_exception_closes_store_regardless_of_commit_outcome(
    persistent_store, monkeypatch, after_replace
):
    live, path = persistent_store
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET", claim="Quartz occurs.", proposed_status=EpistemicStatus.SUPPORTED
    )
    result = validate_evidence_assessment(proposal, live)
    assert result.assessment_stage == AssessmentStage.REJECTED
    assert result.guard_triggered == "MISSING_EVIDENCE_IDS"
    before = path.read_bytes()
    with interrupt_replace(monkeypatch, path, after_replace=after_replace) as pending_path:
        with pytest.raises(OSError, match="injected replacement boundary"):
            live.record_assessment(proposal, result)
    with pytest.raises(EvidenceStoreUnavailableError):
        live.all_assessments()
    with pytest.raises(EvidenceStoreUnavailableError):
        live.find_evidence("TARGET", "quartz")
    reopened = EvidenceStore(path)

    if after_replace:
        assert path.read_bytes() != before
        assert not pending_path.exists()
        (unacknowledged,) = reopened.all_assessments()
        assert unacknowledged.proposal == proposal
        assert unacknowledged.result == result
        # Resubmission is a distinct attempt; it cannot safely stand in for recovery.
        retry = reopened.record_assessment(proposal, result)
        assert retry.assessment_id != unacknowledged.assessment_id
        assert EvidenceStore(path).all_assessments() == [unacknowledged, retry]
    else:
        assert path.read_bytes() == before
        orphan = pending_path.read_bytes()
        assert reopened.all_assessments() == []
        (unacknowledged,) = json.loads(orphan)["assessments"]
        assert unacknowledged["result"] == result.model_dump(mode="json")
        assert pending_path.read_bytes() == orphan
        # A new instance can write without carrying over the abandoned receipt.
        assert reopened.find_evidence("TARGET", "quartz")
        assert not pending_path.exists()
        assert EvidenceStore(path).all_assessments() == []


def test_explicit_reopen_ignores_complete_orphan_without_primary_file(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    live = EvidenceStore(path)
    with interrupt_replace(monkeypatch, path) as pending_path:
        with pytest.raises(OSError, match="injected replacement boundary"):
            live.ingest_source(item_id="ORPHAN", title="Synthetic", pages={1: "Quartz."})
    assert not path.exists()
    with pytest.raises(EvidenceStoreUnavailableError):
        live.list_sources()
    orphan = pending_path.read_bytes()
    assert set(json.loads(orphan)["current_source_by_item"]) == {"ORPHAN"}
    reopened = EvidenceStore(path)
    assert reopened.list_sources() == []
    assert pending_path.read_bytes() == orphan

    fresh = reopened.ingest_source(item_id="FRESH", title="Synthetic", pages={1: "Basalt."})
    assert not pending_path.exists()
    assert EvidenceStore(path).current_source("FRESH") == fresh
    assert EvidenceStore(path).current_source("ORPHAN") is None
