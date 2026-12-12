"""The onboarding video source states what the connector documents (R011, R012, R013, R014).

Static contract test: it reads the committed JSON sources and the documents they
echo, never the network. Every sentence names the document it echoes, so the
video cannot drift away from the connector's own words, every sentence
declares the scene that paints it, and the code and tools scenes name the
documented symbols and counts the repository carries.
"""

# spec: CONN-MARITIME-AIS-MCP-R011
# spec: CONN-MARITIME-AIS-MCP-R012
# spec: CONN-MARITIME-AIS-MCP-R013
# spec: CONN-MARITIME-AIS-MCP-R014
# spec: CONN-MARITIME-AIS-MCP-R015

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "docs/video/script.json"
SCENE = ROOT / "docs/video/scene.json"
CALLER = ROOT / ".github/workflows/connector.yml"
README = ROOT / "README.md"
MAX_SENTENCES = 40
MAX_WORDS = 32
SPEED_RANGE = (80, 260)
SCENE_KINDS = {
    "title",
    "diagram",
    "code",
    "stat",
    "chain",
    "terminal",
    "quote",
    "endcard",
    "canopy",
}
MIN_DISTINCT_KINDS = 6
PRIVATE_IPV4 = re.compile(
    r"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|"
    r"172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b"
)
MACHINE_HOME = re.compile(r"(?i)/(?:home|Users)/[^/\s]+")
ENVIRONMENT_DNS = re.compile(r"(?i)\b(?:[A-Za-z0-9-]+\.)+(?:arpa|local)\b")


def _script() -> dict:
    return json.loads(SCRIPT.read_text(encoding="utf-8"))


def test_the_video_source_shape_is_valid() -> None:
    data = _script()
    assert isinstance(data["voice"], str) and data["voice"]
    assert SPEED_RANGE[0] <= data["speed"] <= SPEED_RANGE[1]
    assert 1 <= len(data["sentences"]) <= MAX_SENTENCES
    for index, sentence in enumerate(data["sentences"]):
        assert isinstance(sentence, dict), index
        assert isinstance(sentence.get("text"), str) and sentence["text"].strip(), index
        assert isinstance(sentence.get("source"), str), index
        if sentence.get("beat") is not None:
            assert isinstance(sentence["beat"], str), index
    scene = json.loads(SCENE.read_text(encoding="utf-8"))
    assert isinstance(scene["title"], str) and scene["title"].strip()
    for slot in ("bg1", "bg2", "accent", "subject", "text"):
        assert re.fullmatch(r"#[0-9a-fA-F]{6}", scene["palette"][slot]), slot


def test_the_video_source_stays_inside_the_sentence_ceiling() -> None:
    assert len(_script()["sentences"]) <= MAX_SENTENCES
    for sentence in _script()["sentences"]:
        assert len(sentence["text"].split()) <= MAX_WORDS


def test_the_video_source_names_its_grounding() -> None:
    for sentence in _script()["sentences"]:
        source = ROOT / sentence["source"]
        assert source.is_file(), sentence["source"]
        if "pip install" in sentence["text"]:
            command = sentence["text"].split("pip install ")[1].split(",")[0]
            assert f"pip install {command}" in source.read_text(encoding="utf-8")


def test_every_sentence_declares_its_scene() -> None:
    """CONN-MARITIME-AIS-MCP-R013: one scene per sentence, kind and ref, grounded."""
    kinds: set[str] = set()
    for index, sentence in enumerate(_script()["sentences"]):
        scene = sentence.get("scene")
        assert isinstance(scene, dict), f"sentence {index} declares no scene"
        kind = scene.get("kind")
        assert kind in SCENE_KINDS, f"sentence {index} declares scene kind {kind!r}"
        ref = scene.get("ref")
        assert isinstance(ref, str) and ref.strip(), (
            f"sentence {index} scene {kind} holds no ref"
        )
        kinds.add(kind)
        if kind == "diagram":
            assert (ROOT / ref).is_file(), ref
        elif kind == "code":
            path, _, span = ref.partition("#")
            target = ROOT / path
            assert target.is_file(), path
            low, _, high = span.removeprefix("L").partition("-L")
            total = len(target.read_text(encoding="utf-8").splitlines())
            assert 1 <= int(low) <= int(high) <= total, ref
        elif kind == "terminal" and "pip install" in sentence["text"]:
            assert ref.startswith("pip install "), ref
        elif kind == "canopy":
            assert ref == "canopy:maritime-ais-mcp", ref
        elif kind == "chain":
            assert ref == "catalogue:auto", ref
        elif kind == "stat":
            assert ref == "specs" and (ROOT / "specs").is_dir(), ref
        elif kind == "title":
            assert ref == "repo", ref
        elif kind == "quote":
            assert ref == "sentence", ref
        elif kind == "endcard":
            assert ref == "links", ref
    assert len(kinds) >= MIN_DISTINCT_KINDS, (
        f"the script paints only {len(kinds)} kinds; a video needs variety"
    )


def test_the_chain_scene_declares_the_selection_rule() -> None:
    """CONN-MARITIME-AIS-MCP-R015: the build driver selects the chain, not the source.

    The chain scene pins no catalogue question: the explainer-video build
    driver selects the qualifying chains by the joinable-window rule — the
    connector in the painted window, every join EXISTS with at most one
    INFERRABLE, longest first — and a scene with no unused qualifying chain
    is dropped rather than painted with gaps.
    """
    scenes = [
        sentence["scene"]
        for sentence in _script()["sentences"]
        if sentence.get("scene", {}).get("kind") == "chain"
    ]
    assert scenes, "the script paints no chain scene"
    for scene in scenes:
        assert scene["ref"] == "catalogue:auto", (
            "a chain scene pins a catalogue question; the build driver "
            "selects the chain by the joinable-window rule"
        )


def test_the_code_scenes_name_a_documented_symbol() -> None:
    """CONN-MARITIME-AIS-MCP-R014: the code span holds a public method the sentence names."""
    item_rule = re.compile(r"^\s*(?:async )?(?:def|class) (\w+)")
    for index, sentence in enumerate(_script()["sentences"]):
        scene = sentence["scene"]
        if scene["kind"] != "code":
            continue
        path, _, span = scene["ref"].partition("#")
        target = ROOT / path
        assert target.suffix == ".py", scene["ref"]
        low, _, high = span.removeprefix("L").partition("-L")
        region = target.read_text(encoding="utf-8").splitlines()[
            int(low) - 1 : int(high)
        ]
        names = {
            match.group(1)
            for line in region
            for match in [item_rule.match(line)]
            if match
        }
        assert names, f"sentence {index} span holds no public method: {scene['ref']}"
        spoken = set(re.findall(r"[a-z0-9]+", sentence["text"].lower()))
        named = any(
            any(
                part in spoken or any(word.startswith(part) for word in spoken)
                for word in spoken
            )
            for name in names
            for part in name.split("_")
        )
        assert named, f"sentence {index} names no method in {scene['ref']}: {names}"


_NUMBER_BASES = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50}
_NUMBER_UNITS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
}


def _spoken_number(word: str) -> int:
    parts = word.lower().split("-")
    if parts[0].isdigit():
        return int(parts[0])
    if parts[0] in _NUMBER_BASES:
        return _NUMBER_BASES[parts[0]] + (
            _NUMBER_UNITS[parts[1]] if len(parts) > 1 else 0
        )
    raise AssertionError(f"the tools sentence states an unparseable number: {word}")


def test_the_tools_sentence_counts_the_contract() -> None:
    """CONN-MARITIME-AIS-MCP-R014: the tools sentence states the contract's own count."""
    tools_sentences = [
        sentence
        for sentence in _script()["sentences"]
        if "read-only tools" in sentence["text"]
    ]
    assert len(tools_sentences) == 1
    sentence = tools_sentences[0]
    assert sentence["scene"]["kind"] == "stat", sentence["scene"]
    match = re.search(
        r"(?i)\b([a-z]+(?:-[a-z]+)?|\d+)\s+read-only tools\b", sentence["text"]
    )
    assert match, sentence["text"]
    contract = (ROOT / "maritime_ais_mcp" / "connector_contracts.py").read_text(
        encoding="utf-8"
    )
    names: set[str] = set()
    for group in re.finditer(r"tools=\(([^)]*)\)", contract):
        names.update(re.findall(r'"([A-Za-z_][A-Za-z0-9_]*)"', group.group(1)))
    assert names, "the connector contract declares no tools"
    assert _spoken_number(match.group(1)) == len(names), sentence["text"]


def test_the_video_source_holds_no_private_content() -> None:
    for path in (SCRIPT, SCENE):
        text = path.read_text(encoding="utf-8")
        assert not PRIVATE_IPV4.search(text), path
        assert not MACHINE_HOME.search(text), path
        assert not ENVIRONMENT_DNS.search(text), path


def test_the_pages_deploy_opts_into_the_video_render() -> None:
    text = CALLER.read_text(encoding="utf-8")
    assert "connector_pipeline.yml@main" in text
    assert "pages-video-enabled: true" in text


def test_the_readme_links_the_rendered_video() -> None:
    text = README.read_text(encoding="utf-8")
    assert "knuckles-team.github.io/maritime-ais-mcp/video/poster.png" in text
    assert "knuckles-team.github.io/maritime-ais-mcp/video/final.mp4" in text
