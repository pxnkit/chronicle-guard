# Data card

## Data policy

The repository contains synthetic scenes and generated post-event text only.

No external benchmark records, web images, personal data, faces, or sensitive scenes are redistributed.

## Visual generation

`chronicle_guard.synthetic.render_scene` creates PNG files from geometric primitives and text labels. A scene is deterministic for a given `SceneSpec`.

Generated fixtures are released under CC0 1.0.

## Schemas

Each sequence includes:

- A `VisualEpisode`
- An immutable `EpisodicRecord`
- One or more `PostEventStatement` records
- Original-event, current-state, and source probes
- Controlled factor labels
- A base scene ID and split

## Integrity

Each PNG has a SHA-256 digest. The digest is stored in the episode and included in the canonical episodic payload.

The benchmark manifest stores a digest over all serialized sequences.

## Privacy

The default data has no people, locations, account identifiers, or user content.

External adapters are disabled by default. Researchers who introduce external images are responsible for licensing, privacy review, takedown handling, and a public source registry.

## Quality checks

- Unique sequence IDs
- Stable scene digests
- Base-scene split isolation
- Balanced fixture conditions
- Gold-answer isolation
- Schema validation
- Round-trip serialization
- Original-evidence integrity after arbitrary text

## Maintenance

Changes to a scene, treatment template, or schema require a version increment and a new dataset digest.

