"""Wuli-art Gemma 4 Prompt Extend checkpoints and GGUF pairs for MiniMax-H3."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import os
import re

from . import catalog, discovery, gguf_meta, model_sections, paths

SECTION = "gemma_extend"
NODE = "MiniMaxH3GemmaPromptExtend"
SHAPES = {(42, 2560): ("E4B", "gemma4v"), (48, 3840): ("12B", "gemma4uv")}


@dataclass(frozen=True)
class Choice:
    reference: str
    file: str
    mmproj: str
    local: bool = False
    copy_of: str = ""
    fmt: str = "gguf"


def gguf_problem(path):
    header = discovery.gguf_header(path)
    if (header["arch"] != "gemma4" or header["kind"] != "model"
            or (header["blocks"], header["width"]) not in SHAPES):
        return "Choose the Gemma 4 E4B or 12B Prompt Extend GGUF language model."
    return ""


def projector_problem(path, projector):
    header = discovery.gguf_header(path)
    size, expected = SHAPES[header["blocks"], header["width"]]
    try:
        meta = gguf_meta.keys(projector, ("clip.vision.projector_type", "clip.vision.projection_dim"))
    except (OSError, ValueError):
        return f"Could not read the {size} projector. Check the mmproj file."
    if (not discovery.gguf_header(projector)["vision"]
            or meta.get("clip.vision.projector_type") != expected
            or meta.get("clip.vision.projection_dim") != header["width"]):
        return f"Use the matching {size} Prompt Extend mmproj. E4B and 12B projectors are different."
    return ""


def _native_files():
    for root in discovery._comfy_roots(("LLM", "text_encoders", "clip")):
        yield from paths.model_tree(root, paths.scan_depth(1), cache_shallow=True).safetensors


def native_path(repo, file):
    """Reuse ComfyUI text encoders as well as downloads in LLM."""
    path = paths.present_file(repo, file)
    if path or not file or os.path.isabs(file) or os.path.isdir(repo) or os.path.isabs(repo):
        return path
    name = os.path.normcase(os.path.normpath(file))
    return next((p for p in _native_files()
                 if os.path.normcase(p).endswith(os.sep + name) and paths.file_is_present(p)), "")


def native_size(path):
    from .embeddings import header

    data = header(path) or {}
    embedding = data.get("model.embed_tokens.weight")
    if isinstance(embedding, dict) and "model.layers.0.post_feedforward_layernorm.weight" in data:
        for (blocks, width), (size, _) in SHAPES.items():
            if (embedding.get("shape") == [262144, width]
                    and f"model.layers.{blocks - 1}.self_attn.q_norm.weight" in data
                    and f"model.layers.{blocks}.self_attn.q_norm.weight" not in data
                    and any(k.startswith(("vision_tower.", "vision_model.")) for k in data)):
                return size
    raise ValueError("Choose a single ComfyUI Gemma 4 E4B or 12B Prompt Extend .safetensors file with vision.")


def _build_model_map():
    mapping, held = {}, []
    for entry in catalog._entries(catalog._data(), SECTION):
        if entry.fmt == catalog.FORMAT_SAFETENSORS:
            if not entry.file.lower().endswith(".safetensors") or entry.mmproj:
                continue
        elif not entry.is_gguf or not entry.mmproj:
            continue
        mapping[entry.label] = Choice(entry.repo, entry.file, entry.mmproj, fmt=entry.fmt)
        held.append((entry.label, model_sections.on_disk(SECTION, entry.fmt, entry.repo, entry.file, entry.mmproj)))
    # A generic Gemma instruct checkpoint has the same shape. Only auto-list
    # H3 conversions. Other local names can be registered through Model list.
    for label, model, projector in discovery.scan_captioner_gguf(arch="gemma4"):
        names = (os.path.basename(model), *discovery.gguf_header(model)["names"])
        if not any(re.search(r"(?i)\bh3[-_ ]+(?:prompt[-_ ]+extend|pe)\b", name.replace("_", "-")) for name in names):
            continue
        if gguf_problem(model) or projector_problem(model, projector):
            continue
        mapping[model_sections.LOCAL_PREFIX + label] = Choice(
            model, "", projector, local=True, copy_of=model_sections.copy_of(held, model, projector))
    for path in _native_files():
        name = os.path.basename(path)
        if not re.fullmatch(r"gemma4_(12b|e4b)_h3_pe_.+\.safetensors", name, re.I):
            continue
        if not paths.file_is_present(path):
            continue
        label = model_sections.LOCAL_PREFIX + name
        mapping[label] = Choice(path, "", "", local=True, copy_of=model_sections.copy_of(held, path),
                                fmt=catalog.FORMAT_SAFETENSORS)
    return mapping


def model_choices(mapping=None):
    if mapping is None:
        mapping = _build_model_map()
    labels = [label for label, choice in mapping.items() if not choice.copy_of]
    return (["!! " + catalog.problem()] if catalog.problem() else []) + (
        labels or ["Add a Gemma Prompt Extend model in Model list"])


def resolve(label):
    mapping = _build_model_map()
    current = model_sections.label_now(mapping, SECTION, label)
    if current:
        return mapping[current]
    raise ValueError("Choose a Gemma Prompt Extend model or add its safetensors file or GGUF pair through Model list.")


def ensure(choice, settings, progress):
    from .nodes import _ensure_file, _ensure_pair

    if choice.fmt == catalog.FORMAT_SAFETENSORS:
        from .gemma_native import check_support
        path = choice.reference if choice.local else native_path(choice.reference, choice.file)
        if not path:
            family = re.match(r"gemma4_(12b|e4b)_", os.path.basename(choice.file), re.I)
            if family:
                check_support(family[1].upper())
            path = _ensure_file(choice.reference, choice.file, "Gemma Prompt Extend", asdict(settings), progress)
        size = native_size(path)
        check_support(size)
        return path, size

    pair = ((choice.reference, choice.mmproj) if choice.local else
            _ensure_pair(choice.reference, choice.file, choice.mmproj, "Gemma Prompt Extend", asdict(settings), progress))
    problem = gguf_problem(pair[0]) or projector_problem(*pair)
    if problem:
        raise ValueError(problem)
    return pair
