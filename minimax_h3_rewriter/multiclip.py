"""Storyboard contract and exports. All frame intervals are half-open at 24 fps."""

from __future__ import annotations

import json
import math
import re

from .api_contract import ContractError, finite_number

PLANNER = "LongMedia Planner"
LEGACY = "LongMedia 0.4.40"
WINDOWS = "LightX2V Windows"
GENERIC = "Generic MultiClip"
TARGETS = [PLANNER, LEGACY, WINDOWS, GENERIC]
GENERATE, EDITED, REDO = "Generate", "Use edited", "Regenerate clip"
FPS = 24
MAX_FRAMES = FPS * 600
MAX_WINDOWS = 121


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)


def windows(frames):
    """Match LightX2V plan_windows, excluding decoder padding from the writing task."""
    if type(frames) is not int or not 1 <= frames <= MAX_FRAMES:
        raise ContractError("Use a driving video of up to 600 seconds.")
    spans = []
    start = 0
    while frames - start > 141:
        spans.append((start, start + 124))
        start += 119
    return spans + [(start, frames)]


def schedule(target, duration, count, frames=None):
    if target not in TARGETS:
        raise ContractError("Unknown MultiClip target.")
    if target == WINDOWS:
        return windows(frames)
    if type(count) is not int or not 2 <= count <= 16:
        raise ContractError("Choose between 2 and 16 clips.")
    if not finite_number(duration) or not count <= duration <= min(count * 150, 600):
        raise ContractError("Allow 1 to 150 seconds per clip, up to 600 seconds total.")
    edges = [round(i * duration * FPS / count) for i in range(count + 1)]
    return list(zip(edges, edges[1:]))


def outline_request(prompt, spans, camera):
    timing = ", ".join(f"{i}: {a / FPS:.3f}-{b / FPS:.3f}s" for i, (a, b) in enumerate(spans, 1))
    return (
        "You plan a continuous film. Output only one JSON object with keys global_prompt "
        "(a short string describing stable cast, roles, setting and style) and beats "
        f"(an array of exactly {len(spans)} short nonempty strings, one action per interval in order). "
        "Describe connected actions, state changes and transitions, not repetitions. "
        "Preserve roles, props, spatial relationships and audio continuity. Use English except quoted dialogue. "
        "When following a driving video, leave unobserved action to the corresponding video interval. "
        "Attached samples, if any, show only the opening interval. " + camera,
        f"Intervals in seconds: {timing}\nRequest: {prompt}",
    )


def outline(raw, spans):
    try:
        data = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
    except (ValueError, RecursionError):
        data = None
    beats = data.get("beats") if isinstance(data, dict) else None
    if not isinstance(beats, list) or len(beats) != len(spans) or not all(
        isinstance(x, str) and x.strip() for x in [data.get("global_prompt"), *beats]
    ):
        raise ContractError(f"The storyboard needs global_prompt and {len(spans)} beats. "
                            "Try a larger output budget or fewer clips. No clip requests were made.")
    return {"version": 1, "global_prompt": data["global_prompt"].strip(), "clips": [
        {"clip_id": f"clip-{i}", "beat": beat.strip(), "duration": (end - start) / FPS, "prompt": ""}
        for i, ((start, end), beat) in enumerate(zip(spans, beats), 1)
    ]}


def read_board(text, *, for_windows=False, redo=0):
    try:
        data = json.loads(text)
    except (TypeError, ValueError, RecursionError):
        data = None
    if (not isinstance(data, dict) or data.get("version") != 1
            or not isinstance(data.get("global_prompt"), str) or not isinstance(data.get("clips"), list)):
        raise ContractError("Choose a MultiClip storyboard or generate one first.")
    limits = (1, MAX_WINDOWS) if for_windows else (2, 16)
    if not limits[0] <= len(data["clips"]) <= limits[1] or not 0 <= redo <= len(data["clips"]):
        raise ContractError("Clip count or regeneration index is outside the selected target's range.")
    clips = []
    ids = set()
    for i, item in enumerate(data["clips"], 1):
        if not isinstance(item, dict):
            raise ContractError(f"Invalid clip {i}.")
        key = item.get("clip_id")
        duration = item.get("duration")
        if (not isinstance(key, str) or not re.fullmatch(r"clip-[1-9]\d{0,2}", key) or key in ids
                or not finite_number(duration) or not 0 < duration <= 150
                or not isinstance(item.get("beat"), str) or not item["beat"].strip()
                or not isinstance(item.get("prompt"), str) or i != redo and not item["prompt"].strip()):
            raise ContractError(f"Check clip {i} ID, duration, beat and prompt in Edit storyboard.")
        ids.add(key)
        clips.append({k: item[k] for k in ("clip_id", "beat", "duration", "prompt")})
    return {"version": 1, "global_prompt": data["global_prompt"], "clips": clips}


def edited_spans(board, target):
    spans = []
    for clip in board["clips"]:
        start = spans[-1][1] if spans else 0
        if start and target == WINDOWS:
            start -= 5
        frames = round(clip["duration"] * FPS)
        if frames < 1:
            raise ContractError("A clip must last at least one frame.")
        spans.append((start, start + frames))
    if target == WINDOWS and (spans != windows(spans[-1][1]) or any(
        not math.isclose((b - a) / FPS, c["duration"]) for (a, b), c in zip(spans, board["clips"])
    )):
        raise ContractError("This storyboard does not match the LightX2V window sequence.")
    return spans


def clip_request(prompt, board, spans, i, target, driving):
    clips = board["clips"]
    start, end = spans[i]
    context = [
        prompt, f"Write ONLY clip {i+1} of {len(clips)} as one complete, self-contained H3 prompt.",
        "Stable context: " + board["global_prompt"],
        "Action in this clip: " + clips[i]["beat"],
        "Maintain subject numbering, clothes, props, positions, lighting and sound across the cut. "
        "Use local timestamps from zero and restart shot numbering with [Shot 1]. "
        "Do not output clip labels, absolute times or a storyboard.",
    ]
    if i:
        context.append("Previous action (do not repeat): " + clips[i-1]["beat"])
        context.append("Previous clip ending for continuity only:\n" + clips[i-1]["prompt"][-1800:])
    if i + 1 < len(clips):
        context.append("Leave this for the next clip: " + clips[i+1]["beat"])
    if driving:
        context.append(f"Use only Video 1 frames [{start}, {end}) at 24 fps. "
                       "Follow the observed movement and cuts. Omit tail padding.")
    if target == WINDOWS and i:
        context.append("The first five frames overlap the previous window. Describe their current state, "
                       "then continue the action without replaying it. Video 1 is the only driver.")
    return "\n\n".join(context)


def export(board, target):
    prompts = [c["prompt"] for c in board["clips"]]
    if target == LEGACY:
        if any(re.search(r"(?im)^\s*(?:#{1,6}\s*)?(?:clip|shot)[ _-]*\d{1,2}\s*:?\s*$", p)
               for p in prompts):
            raise ContractError("Remove standalone Clip or Shot headings for legacy LongMedia. Use [Shot 1] instead.")
        multi = "\n\n".join(f"clip_{n}:\n{p}" for n, p in enumerate(prompts, 1))
    elif target == GENERIC:
        multi = "\n\n".join(f"[Clip {n}]\n{p}" for n, p in enumerate(prompts, 1))
    else:
        multi = encode(prompts) if target == PLANNER else ""
    return encode(board), board["global_prompt"], multi, encode(prompts) if target == WINDOWS else ""


class MiniMaxH3LongMediaPlan:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"storyboard": ("STRING", {"forceInput": True})}}

    RETURN_TYPES = ("H3_LONGMEDIA_CLIP_PLAN",)
    RETURN_NAMES = ("clip_plan",)
    CATEGORY = "MiniMax-H3"
    FUNCTION = "build"
    DESCRIPTION = "Pass MultiClip storyboard durations and prompts directly to LongMedia Cameras or Setup."

    def build(self, storyboard):
        board = read_board(storyboard)
        edited_spans(board, PLANNER)
        clips = [dict(clip_id=c["clip_id"], name=c["beat"][:120], duration=c["duration"],
                      prompt=c["prompt"], seed=None) for c in board["clips"]]
        return (dict(version=1, kind="h3_longmedia_clip_plan", source="MiniMax-H3 MultiClip Writer",
                     global_prompt=board["global_prompt"], clips=clips),)
