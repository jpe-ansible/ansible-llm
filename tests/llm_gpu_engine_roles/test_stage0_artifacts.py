"""Keep benchmark-only model artifacts registered without entering serving profiles."""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGE0_FILE = REPO_ROOT / "llm-models.d/68-gpu-stage0-artifacts.yml"


def _stage0_artifacts() -> list[dict]:
    registry = yaml.safe_load(STAGE0_FILE.read_text(encoding="utf-8"))
    return next(
        entries for key, entries in registry.items()
        if key.startswith("_llm_model_artifacts") or key.endswith("_artifacts")
    )


def test_stage0_artifacts_are_pinned_and_separate_from_campaign_data():
    artifacts = _stage0_artifacts()
    by_id = {artifact["artifact_id"]: artifact for artifact in artifacts}

    assert set(by_id) == {
        "embeddinggemma-2-stage0",
        "opendecider-nano-stage0",
        "laya-typed-decisions-stage0",
    }
    for artifact in artifacts:
        assert len(artifact["revision"]) == 40
        assert artifact["use"] == "benchmark-only"
        assert artifact["model_card_url"].endswith(f"/{artifact['revision']}/README.md")
        assert artifact["model_card_read_date"] == "2026-10-07"
        assert artifact["parameter_count"] > 0
        assert artifact["engines"] in [["vllm"], ["opendecider"], ["laya"]]
        assert artifact["model_task"]
        assert artifact["model_task_source"] in {"model_card", "inferred"}
        assert "model_size" not in artifact
        assert "model_store" not in artifact

    assert by_id["opendecider-nano-stage0"]["engines"] == ["opendecider"]
    assert by_id["laya-typed-decisions-stage0"]["engines"] == ["laya"]
