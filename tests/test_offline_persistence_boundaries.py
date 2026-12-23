"""Synthetic load observations and fail-closed write boundaries."""

import json
from pathlib import Path

import pytest

from padc_evidence_lab import evidence_store
from padc_evidence_lab.evidence_store import EvidenceStore, EvidenceStoreUnavailableError
from padc_evidence_lab.guards import validate_evidence_assessment
from padc_evidence_lab.schema import EpistemicStatus, EvidenceAssessmentProposal


def test_reloaded_collection_cache_cannot_override_current_membership(tmp_path):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    for collection in ("OLD", "CURRENT"):
        store.ingest_source(
            item_id="TARGET",
            title="Synthetic",
            pages={1: "Quartz marker."},
            collection_ids=[collection],
        )
    proposal = EvidenceAssessmentProposal(
        item_id="TARGET", claim="Quartz is present.", proposed_status=EpistemicStatus.SUPPORTED
    )
    record = store.record_assessment(proposal, validate_evidence_assessment(proposal, store))
    payload = json.loads(path.read_text(encoding="utf-8"))
    # Omit legitimate membership and reinsert stale membership in the cache alone.
    payload["collections"] = {"OLD": ["TARGET"]}
    altered = json.dumps(payload).encode("utf-8")
    path.write_bytes(altered)

    reloaded = EvidenceStore(path)
    assert reloaded.items_in_collection("CURRENT") == {"TARGET"}
    assert reloaded.assessments_for_collection("CURRENT") == [record]
    assert reloaded.items_in_collection("OLD") == set()
    with pytest.raises(ValueError, match="Unknown current collection_id: OLD"):
        reloaded.assessments_for_collection("OLD")
    assert path.read_bytes() == altered


@pytest.mark.parametrize("damage", ["malformed", "truncated"])
def test_observed_invalid_json_load_leaves_bytes_in_place(tmp_path, damage):
    path = tmp_path / "state.json"
    EvidenceStore(path).ingest_source(item_id="TARGET", title="Synthetic", pages={1: "Quartz."})
    damaged = b'{"sources": invalid}' if damage == "malformed" else path.read_bytes()[:-1]
    path.write_bytes(damaged)

    with pytest.raises(json.JSONDecodeError):
        EvidenceStore(path)
    assert path.read_bytes() == damaged


def test_observed_page_byte_change_loads_but_invalidates_old_locator(tmp_path):
    path = tmp_path / "state.json"
    store = EvidenceStore(path)
    source = store.ingest_source(item_id="TARGET", title="Synthetic", pages={1: "Quartz."})
    (evidence,) = store.find_evidence("TARGET", "quartz")
    assert store.evidence_is_current(evidence.evidence_id)
    original = path.read_bytes()
    assert original.count(b'"1": "Quartz."') == 1
    altered = original.replace(b'"1": "Quartz."', b'"1": "quartz."')
    path.write_bytes(altered)

    reloaded = EvidenceStore(path)
    current = reloaded.current_source("TARGET")
    assert current is not None
    assert current.pages == {1: "quartz."}
    assert current.text_sha256 == source.text_sha256
    assert reloaded.get_evidence(evidence.evidence_id) == evidence
    assert reloaded.evidence_is_current(evidence.evidence_id) is False
    assert path.read_bytes() == altered


@pytest.mark.parametrize("failure_point", ["partial-write", "replace"])
def test_interrupted_write_closes_live_store_and_retains_successful_disk_state(
    tmp_path, monkeypatch, failure_point
):
    path = tmp_path / "state.json"
    pending_path = tmp_path / "state.json.tmp"
    store = EvidenceStore(path)
    original = store.ingest_source(
        item_id="TARGET",
        title="First revision",
        pages={1: "Quartz."},
        collection_ids=["OLD"],
    )
    original_bytes = path.read_bytes()
    write_text = Path.write_text

    def interrupt_write(target, text, *args, **kwargs):
        assert target == pending_path
        write_text(target, text[:20], *args, **kwargs)
        raise OSError("injected partial write")

    def interrupt_replace(source, destination):
        assert (source, destination) == (pending_path, path)
        assert json.loads(source.read_text(encoding="utf-8"))["collections"] == {
            "NEW": ["TARGET"]
        }
        raise OSError("injected replace failure")

    with monkeypatch.context() as fault:
        if failure_point == "partial-write":
            fault.setattr(Path, "write_text", interrupt_write)
        else:
            fault.setattr(evidence_store.os, "replace", interrupt_replace)
        with pytest.raises(OSError, match="injected"):
            store.ingest_source(
                item_id="TARGET",
                title="Second revision",
                pages={1: "Basalt."},
                collection_ids=["NEW"],
            )

    with pytest.raises(EvidenceStoreUnavailableError):
        store.current_source("TARGET")
    with pytest.raises(EvidenceStoreUnavailableError):
        store.items_in_collection("NEW")
    assert path.read_bytes() == original_bytes
    pending_bytes = pending_path.read_bytes()
    if failure_point == "partial-write":
        with pytest.raises(json.JSONDecodeError):
            json.loads(pending_bytes)
    else:
        candidate = json.loads(pending_bytes)
        staged = candidate["sources"][candidate["current_source_by_item"]["TARGET"]]
        assert staged["revision"] == original.revision + 1
        assert staged["collection_ids"] == ["NEW"]

    reloaded = EvidenceStore(path)
    assert reloaded.current_source("TARGET") == original
    assert reloaded.items_in_collection("OLD") == {"TARGET"}
    assert reloaded.items_in_collection("NEW") == set()
    assert path.read_bytes() == original_bytes
    assert pending_path.read_bytes() == pending_bytes
