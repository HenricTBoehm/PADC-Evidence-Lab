import asyncio
import json
import sys
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from padc_evidence_lab.evidence_store import EvidenceStore
from padc_evidence_lab.schema import AssessmentRecord, EvidenceMatrixResult, SourceSummary


@asynccontextmanager
async def local_session(state_path):
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "padc_evidence_lab"],
        cwd=str(state_path.parent),
        env={"PADC_EVIDENCE_STATE": str(state_path)},
    )
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=15) as session:
            await session.initialize()
            yield session


def tool_payload(result):
    assert not result.is_error, result.content
    if result.structured_content is not None:
        return result.structured_content
    (content,) = result.content
    assert content.type == "text"
    return json.loads(content.text)


def test_stdio_tools_cannot_turn_proposal_fields_into_trusted_facts(tmp_path):
    state_path = tmp_path / "state.json"
    source = EvidenceStore(state_path).ingest_source(
        item_id="TARGET",
        title="Synthetic",
        pages={1: "A quartz marker."},
        expected_page_count=2,
    )

    async def exercise():
        async with local_session(state_path) as session:
            listing = await session.list_tools()
            assert listing.next_cursor is None
            assert sorted(tool.name for tool in listing.tools) == [
                "build_evidence_matrix",
                "find_evidence",
                "list_sources",
                "run_document_review",
                "validate_evidence_assessment",
            ]
            for status, guard in (
                ("S", "UNKNOWN_EVIDENCE_ID"),
                ("NS", "INCOMPLETE_OR_MISSING_DOCUMENT_REVIEW"),
            ):
                response = await session.call_tool(
                    "validate_evidence_assessment",
                    {
                        "proposal": {
                            "item_id": source.item_id,
                            "claim": "A basalt marker is present.",
                            "proposed_status": status,
                            "evidence_ids": ["EV_FABRICATED"],
                            "model_reported_confidence": 1.0,
                            "source_id": "SRC_FABRICATED",
                            "source_revision": 999,
                            "page_number": 999,
                            "verbatim_excerpt": "Invented excerpt",
                            "protocol_complete": True,
                            "declared_text_surface_complete": True,
                            "supporting_artifact_ids": ["REV_FABRICATED", "MIS_FABRICATED"],
                            "structurally_admissible": True,
                            "guard_triggered": "FABRICATED",
                        }
                    },
                )
                record = AssessmentRecord.model_validate(tool_payload(response))
                assert record.result.assessment_stage.value == "REJECTED"
                assert record.result.structurally_admissible is False
                assert record.result.guard_triggered == guard
                assert record.result.supporting_artifact_ids == []

            listing = tool_payload(await session.call_tool("list_sources"))
            (summary,) = [SourceSummary.model_validate(entry) for entry in listing["result"]]
            assert summary.source_id == source.source_id
            assert summary.revision == source.revision
            assert summary.missing_page_numbers == [2]
            assert summary.declared_text_surface_complete is False

    asyncio.run(exercise())
    saved = EvidenceStore(state_path)
    assert saved.current_source(source.item_id) == source
    assert [r.result.guard_triggered for r in saved.all_assessments()] == [
        "UNKNOWN_EVIDENCE_ID",
        "INCOMPLETE_OR_MISSING_DOCUMENT_REVIEW",
    ]
    persisted = json.loads(state_path.read_text(encoding="utf-8"))
    assert set(persisted["sources"]) == {source.source_id}
    for registry in ("evidence_registry", "review_registry", "missingness_registry"):
        assert persisted[registry] == {}


def test_stdio_matrix_keeps_attempts_and_separates_historical_from_current(tmp_path):
    state_path = tmp_path / "state.json"
    store = EvidenceStore(state_path)
    store.ingest_source(
        item_id="TARGET",
        title="Synthetic",
        pages={1: "Quartz marker."},
        collection_ids=["SYNTHETIC"],
    )
    (evidence,) = store.find_evidence("TARGET", "quartz")

    async def submit():
        attempts = []
        async with local_session(state_path) as session:
            for evidence_ids in ([evidence.evidence_id], [], []):
                response = await session.call_tool(
                    "validate_evidence_assessment",
                    {
                        "proposal": {
                            "item_id": "TARGET",
                            "claim": "A quartz marker is present.",
                            "proposed_status": "S",
                            "evidence_ids": evidence_ids,
                            "model_reported_confidence": 1.0,
                        }
                    },
                )
                attempts.append(AssessmentRecord.model_validate(tool_payload(response)))
        return attempts

    accepted, rejected, repeated = asyncio.run(submit())
    assert accepted.result.structurally_admissible is True
    assert accepted.result.supporting_artifact_ids == [evidence.evidence_id]
    for attempt in (rejected, repeated):
        assert attempt.result.structurally_admissible is False
        assert attempt.result.guard_triggered == "MISSING_EVIDENCE_IDS"
        assert attempt.result.supporting_artifact_ids == []
    assert len({r.assessment_id for r in (accepted, rejected, repeated)}) == 3

    store = EvidenceStore(state_path)
    assert store.all_assessments() == [accepted, rejected, repeated]
    assert store.provenance_valid_for_record(accepted) is True
    store.ingest_source(
        item_id="TARGET",
        title="Synthetic revision",
        pages={1: "Basalt marker."},
        collection_ids=["SYNTHETIC"],
    )

    async def matrix_after_restart():
        async with local_session(state_path) as session:
            response = await session.call_tool(
                "build_evidence_matrix", {"collection_id": "SYNTHETIC"}
            )
            return EvidenceMatrixResult.model_validate(tool_payload(response))

    matrix = asyncio.run(matrix_after_restart())
    assert matrix.total_assessments == 3
    assert matrix.stage_counts == {"ADMISSIBLE": 1, "REJECTED": 2}
    assert {row.assessment_id for row in matrix.rows} == {
        accepted.assessment_id,
        rejected.assessment_id,
        repeated.assessment_id,
    }
    rows = {row.assessment_id: row for row in matrix.rows}
    historical = rows[accepted.assessment_id]
    assert historical.structurally_admissible is True
    assert historical.evidence_ids == historical.supporting_artifact_ids == [evidence.evidence_id]
    for attempt in (rejected, repeated):
        row = rows[attempt.assessment_id]
        assert row.structurally_admissible is False
        assert row.guard_triggered == "MISSING_EVIDENCE_IDS"
        assert row.supporting_artifact_ids == []
    for row in matrix.rows:
        assert row.provenance_valid is False
        assert row.adjudicated_status is None
    assert EvidenceStore(state_path).all_assessments() == [accepted, rejected, repeated]


def test_stdio_reports_technical_error_and_requires_fresh_server_after_failed_write(tmp_path):
    state_path = tmp_path / "state.json"
    source = EvidenceStore(state_path).ingest_source(
        item_id="TARGET",
        title="Synthetic",
        pages={1: "Quartz marker."},
        collection_ids=["SYNTHETIC"],
    )
    original = state_path.read_bytes()
    # Block the genuine temporary-file write inside the child server.
    blocked_path = state_path.with_suffix(".json.tmp")
    blocked_path.mkdir()
    proposal = {
        "proposal": {"item_id": source.item_id, "claim": "Unreviewed marker.", "proposed_status": "NE"}
    }

    def error_message(response):
        assert response.is_error is True
        assert response.structured_content is None
        (content,) = response.content
        assert content.type == "text"
        return content.text

    async def exercise():
        async with local_session(state_path) as session:
            assert tool_payload(await session.call_tool("list_sources"))["result"]
            first = await session.call_tool("validate_evidence_assessment", proposal)
            # MCP keeps the original filesystem exception in the server log.
            assert error_message(first) == "Error executing tool validate_evidence_assessment"
            blocked_path.rmdir()
            for name, arguments in (
                ("list_sources", {}),
                ("find_evidence", {"item_id": source.item_id, "query": ""}),
                ("run_document_review", {"item_id": "ABSENT", "claim": "Unreviewed marker."}),
                ("validate_evidence_assessment", proposal),
                ("build_evidence_matrix", {"collection_id": "SYNTHETIC"}),
            ):
                response = await session.call_tool(name, arguments)
                assert "Evidence store unavailable" in error_message(response)
            assert state_path.read_bytes() == original
            assert not blocked_path.exists()

        async with local_session(state_path) as session:
            response = await session.call_tool("build_evidence_matrix", {"collection_id": "SYNTHETIC"})
            assert EvidenceMatrixResult.model_validate(tool_payload(response)).rows == []

    asyncio.run(exercise())
    assert state_path.read_bytes() == original
