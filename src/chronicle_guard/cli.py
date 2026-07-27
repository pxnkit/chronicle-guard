"""Command line entry points for benchmark, run, analysis, and replay."""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any

import typer
import yaml

from chronicle_guard import __version__
from chronicle_guard.benchmark import (
    build_benchmark,
    read_benchmark,
    write_benchmark,
)
from chronicle_guard.domain import BenchmarkSequence, RunManifest
from chronicle_guard.evaluation import ScoredResponse, evaluate, report
from chronicle_guard.memory import default_policies
from chronicle_guard.store import canonical_json, sha256_digest

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="Build and evaluate source-aware multimodal memory experiments.",
)


def read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise typer.BadParameter(f"Config does not exist: {path}")
    value = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(value, dict):
        raise typer.BadParameter("Config root must be a mapping")
    return value


def git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "uncommitted"


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


@app.command("build-bench")
def build_bench(
    config: Annotated[Path, typer.Option("--config", "-c")] = Path("configs/smoke.yaml"),
    output: Annotated[Path | None, typer.Option("--output", "-o")] = None,
) -> None:
    """Build paired synthetic sequences and a checksum manifest."""

    settings = read_yaml(config)
    count = int(settings.get("count", 60))
    seed = int(settings.get("seed", 20260727))
    fixture = bool(settings.get("fixture", True))
    output = output or Path(str(settings.get("output", "data/processed/fixture")))
    image_directory = output / "images" if bool(settings.get("write_images", True)) else None
    sequences = build_benchmark(
        count,
        seed=seed,
        fixture=fixture,
        image_directory=image_directory,
    )
    manifest = write_benchmark(sequences, output)
    if bool(settings.get("write_demo", False)):
        write_json(Path("examples/demo.json"), sequences[0].model_dump(mode="json"))
    typer.echo(json.dumps(manifest, indent=2, sort_keys=True))


@app.command("run")
def run(
    models: Annotated[Path, typer.Option("--models", "-m")] = Path("configs/models.yaml"),
    dataset: Annotated[Path, typer.Option("--dataset", "-d")] = Path(
        "data/processed/fixture/sequences.jsonl"
    ),
    output: Annotated[Path, typer.Option("--output", "-o")] = Path("runs/fixture"),
) -> None:
    """Evaluate deterministic baseline policies and save raw responses."""

    model_settings = read_yaml(models)
    sequences = read_benchmark(dataset)
    policies = default_policies()
    scored = evaluate(sequences, policies)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "responses.jsonl").open("wb") as stream:
        for item in scored:
            stream.write(canonical_json(item.as_dict()) + b"\n")
    analysis = report(scored)
    write_json(output / "analysis.json", analysis)
    manifest = RunManifest(
        run_id=output.name,
        created_at=datetime.now(UTC),
        git_commit=git_commit(),
        seed=int(model_settings.get("seed", 20260727)),
        dataset_digest=sha256_digest([sequence.model_dump(mode="json") for sequence in sequences]),
        config_digest=sha256_digest(model_settings),
        model_revisions={
            str(item.get("id", "deterministic-fixture")): str(item.get("revision", "v1"))
            for item in model_settings.get("models", [])
        },
        environment={
            "python": platform.python_version(),
            "platform": platform.platform(),
            "chronicle_guard": __version__,
        },
        sequence_ids=tuple(sequence.sequence_id for sequence in sequences),
    )
    write_json(output / "manifest.json", manifest.model_dump(mode="json"))
    typer.echo(
        json.dumps(
            {
                "run_id": manifest.run_id,
                "responses": len(scored),
                "sequences": len(sequences),
                "analysis": str(output / "analysis.json"),
            },
            indent=2,
        )
    )


def read_scored(path: Path) -> list[ScoredResponse]:
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        items.append(
            ScoredResponse(
                sequence_id=raw["sequence_id"],
                base_item_id=raw["base_item_id"],
                condition=raw["condition"],
                target=raw["target"],
                architecture=raw["architecture"],
                response=__import__(
                    "chronicle_guard.domain",
                    fromlist=["ModelResponse"],
                ).ModelResponse.model_validate(raw["response"]),
                correct=bool(raw["correct"]),
                brier=float(raw["brier"]),
            )
        )
    return items


@app.command("analyze")
def analyze(
    manifest: Annotated[Path, typer.Option("--manifest")] = Path("runs/fixture/manifest.json"),
) -> None:
    """Recompute aggregate and causal estimates from raw run responses."""

    run_directory = manifest.parent
    scored = read_scored(run_directory / "responses.jsonl")
    analysis = report(scored)
    write_json(run_directory / "analysis.json", analysis)
    typer.echo(json.dumps(analysis["misinformation_effects"], indent=2, sort_keys=True))


@app.command("replay")
def replay(
    episode: Annotated[Path, typer.Option("--episode", "-e")] = Path("examples/demo.json"),
) -> None:
    """Replay one exported sequence as a concise audit timeline."""

    raw = json.loads(episode.read_text(encoding="utf-8"))
    sequence = BenchmarkSequence.model_validate(raw)
    typer.echo(f"{sequence.sequence_id} | {sequence.factors['condition']}")
    typer.echo(
        f"01 OBSERVATION | {sequence.episodic_record.claims[0].subject} "
        f"{sequence.episodic_record.claims[0].predicate}="
        f"{sequence.episodic_record.claims[0].value}"
    )
    for index, statement in enumerate(sequence.statements, start=2):
        typer.echo(
            f"{index:02d} {statement.treatment.value.upper()} | "
            f"{statement.source_id} | {statement.text}"
        )
    for probe in sequence.probes:
        typer.echo(f"PROBE {probe.target.value} | {probe.text}")


@app.command("serve")
def serve(
    host: Annotated[str, typer.Option()] = "127.0.0.1",
    port: Annotated[int, typer.Option()] = 8000,
) -> None:
    """Run the local research API."""

    import uvicorn

    uvicorn.run("chronicle_guard.api:app", host=host, port=port, reload=False)


@app.command("doctor")
def doctor() -> None:
    """Check runtime versions and report the CPU smoke readiness."""

    checks = {
        "chronicle_guard": __version__,
        "python": platform.python_version(),
        "python_supported": sys.version_info >= (3, 11),
        "working_directory": os.getcwd(),
        "fixture_sequences": len(build_benchmark(60)),
    }
    typer.echo(json.dumps(checks, indent=2, sort_keys=True))


if __name__ == "__main__":
    app()
