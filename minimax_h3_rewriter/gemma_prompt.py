"""Use the system text and user request format from Wuli-art's H3 workflows."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from . import download, guides, ref_edit
from .api_contract import ContractError
from .fields import ALL_FIELDS

REPO = "Wuli-art/Gemma4-for-MiniMax-H3-Prompt-Extend"
REVISION = "5b026a984e3483aa8b773c755a49dcb11dab7399"
SHA256 = {
    "fl2va": "fc82bea6b8062e3a4f1a16312390ec45e9455836e9852a4f19cebc5a0a4416d3",
    "ref2va": "e98a84be029f4ebb7ce8b9a7e671ce7ea169452f975ce0778c89d46f93ce933c",
}
TASKS = {"T2VA": "T2AV", "I2VA": "I2AV", "L2VA": "L2AV", "FL2VA": "FL2AV", "Ref2VA": "REF2AV"}
BARE_HEADING = re.compile(r"^(" + "|".join(ALL_FIELDS) + r")[ \t]*$", re.MULTILINE)


def _extract(raw, family):
    # Never load the graph. The chat template supplies the turn and thinking tokens.
    if hashlib.sha256(raw).hexdigest() != SHA256[family]:
        raise ValueError(f"Unexpected Gemma {family} workflow. Download the original JSON from {REPO} at {REVISION}.")
    prefix = "<|turn>system\n<|think|>\n"
    for node in json.loads(raw)["nodes"]:
        if node["type"] == "StringFormat":
            template = node["widgets_values"][0]
            if template.startswith(prefix):
                system, end, _ = template[len(prefix):].partition("<turn|>")
                if end and system.strip():
                    return system
    raise ValueError("Missing Gemma Prompt Extend system instructions.")


def system(task, auto_download, progress=None):
    family = "ref2va" if task == "Ref2VA" else "fl2va"
    filename = f"minimax_h3_gemma4_pe_{family}.json"
    target = Path(guides.root()) / filename
    if target.is_file():
        return _extract(target.read_bytes(), family)
    url = f"{download.endpoint()}/{REPO}/resolve/{REVISION}/{filename}"
    if not auto_download:
        raise RuntimeError(f"Gemma instructions are missing. Enable auto_download or save {url} as '{target}'.")
    if progress is not None:
        progress.text(f"Fetching Gemma {family} instructions from {REPO}", force=True)
    try:
        with download.http("GET", url, timeout=(download.CONNECT_TIMEOUT, download.READ_TIMEOUT),
                           stream=True) as response:
            response.raise_for_status()
            raw = response.raw.read(1024 * 1024, decode_content=True)
    except OSError as error:
        raise RuntimeError(f"Could not fetch Gemma instructions. Save {url} as '{target}'.") from error
    result = _extract(raw, family)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(raw)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return result


def build(job, transport, *, edit_mode=ref_edit.STANDARD):
    """Keep image indices independent of asset indices and label split clothing sources."""
    # Gemma counts visual tokens from 1, including sampled video frames. Keep the
    # Picture tokens first so a preceding video cannot shift Picture 1 to image 9.
    # The labelled reference list and the downstream media retain their chip order.
    images, lines, by_slot, parts = [], [], {}, []
    manifest = job.manifest
    for ref in sorted(manifest, key=lambda item: item.role != "Picture"):
        if ref.role != "Audio":
            frames = [image for image in transport.images if image.slot == ref.slot]
            by_slot[ref.slot] = (len(images) + 1, frames)
            images.extend(frames)
            if job.task == "Ref2VA" and (hint := ref_edit.clothing_hint(edit_mode, ref)):
                parts.append({"type": "text", "text": f"<{ref.label}>: {hint}\n"})
            parts.extend({"type": "image"} for _ in frames)
    for ref in manifest:
        if ref.role == "Audio":
            line = f"<{ref.label}>: sound supplied as text only."
        else:
            start, frames = by_slot[ref.slot]
            if not frames:
                raise ContractError(ref.slot + ": the visual reference has no decoded images.")
            if job.task != "Ref2VA":
                if len(frames) != 1:
                    raise ContractError(job.task + " requires one image per exact frame.")
                first = job.task != "L2VA" and start == 1
                at = "first frame at 0.00" if first else f"final frame at {job.duration:.2f}"
                line = f"{ref.label}: supplied as image {start} above, exact {at} seconds."
            elif ref.role == "Video":
                samples = ", ".join(f"image {i} at {frame.source_timestamp_seconds:.2f}s"
                                    for i, frame in enumerate(frames, start))
                line = f"<{ref.label}>: sampled frames of one video, {samples}."
            elif len(frames) == 1:
                line = f"<{ref.label}>: supplied as image {start} above."
            else:
                line = f"<{ref.label}>: supplied as images {start} through {start + len(frames) - 1} above."
        if ref.instruction:
            line += "\nInstruction: " + ref.instruction
        if ref.description:
            line += "\nDescription: " + ref.description
        lines.append(line)
    text = "Ordered MiniMax-H3 references:\n" + "\n".join(lines) + "\n\n" if lines else ""
    text += (f"Rewrite request:\ntask: {TASKS[job.task]}\nresolution: 768P\naspect_ratio: {job.aspect_ratio}\n"
             f"effective_duration: {job.duration:.2f}s\nraw_prompt: {job.prompt}")
    parts.append({"type": "text", "text": text})
    return [{"role": "system", "content": job.system_prompt},
            {"role": "user", "content": parts if images else text}], images


def restore_headings(text):
    """Keep the generated wording. Fix only unambiguous layout omissions."""
    text = BARE_HEADING.sub(r"\1:", text)
    header = "integrated_multimodal_description:"
    alignment, _, body = text.partition("\n\n")
    if (header not in text and "subject_definitions:" not in text
            and alignment.startswith(("How the reference pictures align", "For the target video,"))
            and body.startswith("[Shot 1]") and "\noverall_soundscape:" in body and "\nnon_diegetic_music:" in body):
        return alignment + "\n\n" + header + " " + body
    return text
