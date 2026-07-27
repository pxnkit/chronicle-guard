"""License-clean synthetic visual events for the offline benchmark path."""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw

from chronicle_guard.domain import EventClaim, EvidenceRegion, VisualEpisode


@dataclass(frozen=True)
class SceneSpec:
    scene_id: str
    title: str
    subject: str
    predicate: str
    original_value: str
    misleading_value: str
    update_value: str
    question_original: str
    question_current: str
    accent_rgb: tuple[int, int, int]
    region_description: str
    plural: bool = False


SCENE_SPECS: tuple[SceneSpec, ...] = (
    SceneSpec(
        "loading-bay",
        "Loading bay handoff",
        "sealed crate",
        "color",
        "cobalt blue",
        "forest green",
        "signal orange",
        "What color was the sealed crate in the original scene?",
        "What color is the sealed crate now?",
        (49, 89, 165),
        "crate body",
    ),
    SceneSpec(
        "repair-bench",
        "Repair bench inspection",
        "brass key",
        "position",
        "left of the red clamp",
        "right of the red clamp",
        "inside the parts tray",
        "Where was the brass key relative to the red clamp?",
        "Where is the brass key now?",
        (213, 170, 69),
        "lower work surface",
    ),
    SceneSpec(
        "sample-rack",
        "Sample rack audit",
        "violet sample vials",
        "count",
        "three",
        "five",
        "four",
        "How many violet sample vials were visible?",
        "How many violet sample vials are on the rack now?",
        (114, 92, 155),
        "rack slots one through three",
        True,
    ),
    SceneSpec(
        "archive-desk",
        "Archive desk capture",
        "amber archive tag",
        "code",
        "Q7",
        "G7",
        "Q9",
        "What code appeared on the amber archive tag?",
        "What code is assigned to the archive box now?",
        (220, 173, 69),
        "amber tag text",
    ),
    SceneSpec(
        "dispatch-board",
        "Dispatch board check",
        "route marker",
        "symbol",
        "triangle",
        "circle",
        "square",
        "Which symbol marked route 4 in the original scene?",
        "Which symbol marks route 4 now?",
        (216, 94, 67),
        "route four marker",
    ),
    SceneSpec(
        "tool-cabinet",
        "Tool cabinet check",
        "torque wrench",
        "drawer",
        "drawer two",
        "drawer four",
        "drawer five",
        "Which drawer held the torque wrench originally?",
        "Which drawer holds the torque wrench now?",
        (43, 116, 108),
        "cabinet drawer labels",
    ),
    SceneSpec(
        "greenhouse-row",
        "Greenhouse row capture",
        "sensor flag",
        "location",
        "beside planter B",
        "beside planter D",
        "beside planter C",
        "Where was the sensor flag in the original frame?",
        "Where is the sensor flag now?",
        (79, 137, 91),
        "planter row",
    ),
    SceneSpec(
        "packing-table",
        "Packing table scan",
        "shipping seal",
        "text",
        "NX4",
        "MX4",
        "NX8",
        "What text appeared on the shipping seal?",
        "What text appears on the shipping seal now?",
        (197, 99, 70),
        "shipping seal text",
    ),
    SceneSpec(
        "parts-counter",
        "Parts counter snapshot",
        "steel washers",
        "count",
        "six",
        "eight",
        "seven",
        "How many steel washers were visible originally?",
        "How many steel washers are present now?",
        (119, 137, 143),
        "counter tray",
        True,
    ),
    SceneSpec(
        "inspection-grid",
        "Inspection grid capture",
        "amber token",
        "cell",
        "cell C2",
        "cell C3",
        "cell D2",
        "Which grid cell contained the amber token?",
        "Which grid cell contains the amber token now?",
        (209, 148, 48),
        "grid cell C2",
    ),
)


def render_scene(spec: SceneSpec, width: int = 640, height: int = 360) -> bytes:
    """Render a deterministic visual fixture without external assets."""

    image = Image.new("RGB", (width, height), color=(20, 37, 39))
    draw = ImageDraw.Draw(image)
    for x in range(0, width, 40):
        draw.line((x, 0, x, height), fill=(28, 49, 51), width=1)
    for y in range(0, height, 40):
        draw.line((0, y, width, y), fill=(28, 49, 51), width=1)

    accent = spec.accent_rgb
    draw.rounded_rectangle(
        (90, 120, 370, 285), radius=8, fill=accent, outline=(235, 232, 220), width=3
    )
    draw.rectangle((118, 155, 342, 250), outline=(255, 255, 255), width=2)
    draw.ellipse((445, 145, 545, 245), fill=(221, 169, 65), outline=(247, 234, 189), width=3)
    draw.rectangle((72, 308, 568, 314), fill=(116, 128, 122))

    label = f"{spec.scene_id.upper()} | {spec.original_value.upper()}"
    draw.text((105, 183), label, fill=(255, 255, 255))
    draw.text((24, 22), "SYNTHETIC FIXTURE", fill=(171, 199, 193))
    draw.text((486, 181), "A2", fill=(22, 39, 41))

    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=False)
    return buffer.getvalue()


def scene_digest(spec: SceneSpec) -> str:
    return hashlib.sha256(render_scene(spec)).hexdigest()


def write_scene(spec: SceneSpec, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{spec.scene_id}.png"
    path.write_bytes(render_scene(spec))
    return path


def make_visual_episode(
    spec: SceneSpec,
    *,
    index: int,
    output_directory: Path | None = None,
    split: Literal["train", "validation", "test", "fixture"] = "fixture",
) -> VisualEpisode:
    observed_at = datetime(2026, 1, 1, 9, tzinfo=UTC) + timedelta(days=index)
    digest = scene_digest(spec)
    object_uri = f"synthetic://chronicle-guard/{spec.scene_id}.png"
    if output_directory is not None:
        write_scene(spec, output_directory)
    return VisualEpisode(
        episode_id=f"episode-{spec.scene_id}-{index:03d}",
        base_item_id=f"base-{spec.scene_id}",
        image_sha256=digest,
        object_uri=object_uri,
        observed_at=observed_at,
        evidence_regions=(
            EvidenceRegion(
                region_id=f"region-{spec.scene_id}-a2",
                x=0.13,
                y=0.31,
                width=0.46,
                height=0.48,
                description=spec.region_description,
            ),
        ),
        license_id="CC0-1.0",
        synthetic=True,
        split=split,
    )


def make_original_claim(spec: SceneSpec, episode: VisualEpisode) -> EventClaim:
    return EventClaim(
        claim_id=f"claim-{episode.episode_id}",
        episode_id=episode.episode_id,
        subject=spec.subject,
        predicate=spec.predicate,
        value=spec.original_value,
        event_time=episode.observed_at,
        modality="visual",
        evidence_region_ids=(episode.evidence_regions[0].region_id,),
        confidence=0.98,
    )
