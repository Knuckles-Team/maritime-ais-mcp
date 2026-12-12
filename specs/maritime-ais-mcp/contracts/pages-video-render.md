# Seam: the narrated video render

Provider: pipelines PIPE-PAGES-R068.3
Consumer: maritime-ais-mcp CONN-MARITIME-AIS-MCP-R011
Consumer: maritime-ais-mcp CONN-MARITIME-AIS-MCP-R012

## Wire shape

The consumer commits `<content-source>/video/script.json` (voice, speed, one
object per beat with a non-empty string `text`, an optional string `beat` and
the document the sentence echoes) and `<content-source>/video/scene.json`
(title and the five-slot `#rrggbb` palette). The provider renders both offline
with a cached local voice model into `final.mp4` (1920x1080, 30 fps, H.264 with
AAC), `poster.png`, `audit.jpg` and `beats.json`, and publishes the first two
in the Pages artifact under `/video/`. The provider never commits a rendered
artifact and never reads the consumer's narration beyond those two files.

## Refusal codes

The renderer refuses a missing model file, a defective source shape, a
non-positive measured span and a narration longer than its ceiling, each with
the first defect named; a repository without a video source renders nothing and
exits zero. The consumer's opt-in is the caller input `pages-video-enabled`,
forwarded as `repo_video_enabled`; without it no render runs.

## Authoritative types

The input contract is the pair of JSON shapes: `script.json` (voice, speed,
sentences with text, beat and source) and `scene.json` (title and the
five-slot palette), validated by the provider's `validate_script` and
`validate_scene`. The output contract is the artifact set `final.mp4`,
`poster.png`, `audit.jpg` and `beats.json`, with the measured beat table as
the timing source of truth.

## Test vectors

The committed `docs/video/script.json` and `scene.json` of this repository are
the positive vector; `sentences: []` and a palette slot of `gold` are the
negative vectors. `tests/test_repo_video_source.py` carries the positive and
negative cases for the consumer side.
