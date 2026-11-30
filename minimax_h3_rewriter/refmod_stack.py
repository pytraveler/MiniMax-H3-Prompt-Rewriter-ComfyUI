"""Ordered RefMod components shared by the adapter, library and H3 writers."""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter
from dataclasses import dataclass, replace

from . import refmods

TYPE = "H3_REWRITER_REFMOD_STACK"
EXTERNAL_TYPE = "H3_REF_MODS"
INPUT = "refmod_stack"
TOOLTIP = (
    "A RefMod Stack, used in Ref2VA (Ref2AV on the Omni Rewriter). "
    "Use the input checkbox for the whole stack or its chips for individual components."
)
SLOT = re.compile(r"mod_[a-f0-9]{24}\Z")
MAX_COMPONENTS = 128
VERSION = 1
UI_KEY = "minimax_h3_refmod_stack"


@dataclass(frozen=True)
class Entry:
    slot: str
    source_id: str
    copy: int
    mod: refmods.RefMod
    library_name: str = ""


@dataclass(frozen=True)
class Stack:
    entries: tuple[Entry, ...] = ()
    version: int = VERSION

    def __post_init__(self):
        if self.version != VERSION:
            raise ValueError("Unsupported RefMod Stack version.")
        if len(self.entries) > MAX_COMPONENTS:
            raise ValueError(f"A RefMod Stack can hold up to {MAX_COMPONENTS} components including copies.")
        slots = [entry.slot for entry in self.entries]
        if len(set(slots)) != len(slots):
            raise ValueError("The RefMod Stack contains duplicate component IDs.")


def digest(*parts) -> str:
    data = json.dumps(parts, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(data).hexdigest()[:24]


def component(source_id: str, copy: int, mod: refmods.RefMod, strength: float, library_name="") -> Entry:
    slot = "mod_" + digest(source_id, mod.channel, copy)
    return Entry(slot, source_id, copy, replace(mod, strength=strength), library_name)


def disabled(layout) -> bool:
    """Works with parsed layouts or the hidden JSON widget."""
    if isinstance(layout, str):
        try:
            layout = json.loads(layout)
        except ValueError:
            return False
    off = layout.get("off") if isinstance(layout, dict) else None
    return isinstance(off, list) and INPUT in off


def expand(supplied, stack: Stack | None, layout, active: bool) -> dict:
    if not active or stack is None or disabled(layout):
        return supplied or {}
    if not isinstance(stack, Stack):
        raise ValueError("Connect a RefMod Stack to 'refmod_stack'.")
    return {**(supplied or {}), **{entry.slot: entry.mod for entry in stack.entries}}


def lazy_inputs(inputs: dict, active: bool, layout) -> list[str]:
    if active and INPUT in inputs and inputs[INPUT] is None and not disabled(layout):
        return [INPUT]
    return []


def input_socket():
    from comfy_api.latest import io

    return io.Custom(TYPE).Input(INPUT, optional=True, lazy=True, tooltip=TOOLTIP)


def ordered_slots(supplied: dict, order) -> list[str]:
    """Regular sockets keep their numeric order, then new stack components in source order."""
    def number(name):
        tail = name.rsplit("_", 1)[-1]
        return int(tail) if tail.isdigit() else 0

    regular = sorted((name for name in supplied if not SLOT.fullmatch(name)), key=number)
    defaults = regular + [name for name in supplied if SLOT.fullmatch(name)]
    return list(dict.fromkeys(name for name in (*order, *defaults) if name in supplied))


def check_limits(items, node_id=None, maximum=None) -> None:
    """Check the combined stack and regular slots before an encoder would truncate it."""
    from . import checks
    from .progress import refuse

    items = list(items)
    if not any(SLOT.fullmatch(slot) for slot, _ in items):
        return
    if maximum is not None and len(items) > maximum:
        refuse(node_id, f"This writer can use {maximum} references. Switch off extra chips.")
    counts = Counter("Picture" if role == "Subject" else role for _, role in items)
    over = checks.over_capacity("Ref2VA", counts)
    if over:
        details = ", ".join(f"{role}: {count}/{limit}" for role, count, limit in over)
        refuse(node_id, f"The active references exceed H3 capacity ({details}). Switch off extra chips.")


def id_signature(supplied: dict) -> tuple:
    return tuple((slot, mod.strength) for slot, mod in supplied.items() if SLOT.fullmatch(slot))


def _library_file(value, roots: list[str]) -> str:
    path = getattr(value, "path", "")
    if not isinstance(path, str) or not path or not os.path.isabs(path):
        return ""
    full = os.path.realpath(path if path.lower().endswith(".safetensors") else path + ".safetensors")
    try:
        if any(os.path.commonpath([os.path.normcase(full), root]) == root for root in roots
               if os.path.splitdrive(full)[0].lower() == os.path.splitdrive(root)[0].lower()):
            return full
    except ValueError:
        pass
    return ""


def _file_member(path, kind, shape, name, value):
    meta, tensors = refmods.read_header(path)
    if not meta:
        return None, {}
    if meta.get("kind") != "bundle":
        if meta.get("kind") == kind and refmods._shape(tensors, "latent") == shape:
            return None, meta
        return None, {}
    members = meta.get("members")
    if not isinstance(members, list):
        return None, {}
    matches = [
        (index, one) for index, one in enumerate(members[:refmods.BUNDLE_LIMIT])
        if isinstance(one, dict) and one.get("kind") == kind
        and refmods._shape(tensors, f"ref_{index}") == shape
    ]
    member = getattr(value, "member", None)
    if type(member) is int:
        matches = [(index, one) for index, one in matches if index == member]
    elif len(matches) > 1:
        matches = [(index, one) for index, one in matches if one.get("name") == name]
    return matches[0] if len(matches) == 1 else (None, {})


def _identity(value, latent, path, kind, name, member, meta):
    recorded = getattr(value, "path", "")
    if path and meta:
        return digest(os.path.normcase(path), member, kind)
    # An external object can be constructed in memory. Its name alone need
    # not identify it, so include the contents when no file member was found.
    import torch

    host = latent.detach().cpu().contiguous().view(torch.uint8)
    fingerprint = hashlib.sha256(memoryview(host.numpy())).hexdigest()
    return digest(recorded if isinstance(recorded, str) else "", kind, name, tuple(latent.shape), fingerprint)


def _external_mod(value, roots, vae, audio_vae):
    import torch

    latent = getattr(value, "latent", None)
    kind = getattr(value, "kind", None)
    shape = list(latent.shape) if isinstance(latent, torch.Tensor) else []
    if (kind not in refmods.VISUAL_KINDS + (refmods.AUDIO_KIND,)
            or not shape or shape[0] != 1 or not refmods._fits(kind, shape)
            or not latent.is_floating_point() or latent.layout != torch.strided):
        raise ValueError("Expected an H3 visual latent [1,24,T,H,W] or audio latent [1,32,2,T].")
    name = str(getattr(value, "name", "") or "RefMod")
    path = _library_file(value, roots)
    member, meta = _file_member(path, kind, shape, name, value) if path else (None, {})
    source_id = _identity(value, latent, path, kind, name, member, meta)
    pair_id = "stack:" + source_id
    if path and meta:
        stem = os.path.splitext(path)[0]
        pair, _channel = refmods.split_pair(os.path.basename(stem))
        pair_id = "stack:" + digest(os.path.normcase(os.path.join(os.path.dirname(stem), pair)))
    mod = refmods.RefMod(
        name=name, kind=kind, latent=latent, pair_id=pair_id,
        source=str(getattr(value, "source", "") or meta.get("source") or ""),
        subject_name=refmods._text(getattr(value, "subject_name", ""), refmods.NAME_LIMIT),
        appearance=refmods._text(getattr(value, "appearance", "")),
        voice=refmods._text(getattr(value, "voice_description", "")),
        concept=str(getattr(value, "concept_type", "") or ""),
        description=refmods._text(getattr(value, "description", "")),
        retained_attributes=refmods._text(getattr(value, "retained_attributes", "")),
    )
    warning = ""
    if path and member is None and kind in refmods.VISUAL_KINDS and meta.get("enc_times"):
        try:
            mod.pictures, mod.times = refmods.stored_pictures(path, meta)
        except (OSError, ValueError, RuntimeError) as error:
            warning = f"'{name}': saved frames could not be read ({error})."
    refmods.prepare_view(mod, vae, audio_vae)
    return source_id, mod, warning


def from_external(batches, vae=None, audio_vae=None) -> tuple[Stack, list[str]]:
    """Normalize the adapter's ComfyUI list of H3_REF_MODS values."""
    roots = [os.path.normcase(os.path.realpath(root)) for root in refmods.roots()]
    copies: Counter = Counter()
    loaded = {}
    entries = []
    warnings = []
    for batch in batches:
        if batch is None:
            continue
        if not isinstance(batch, (list, tuple)):
            raise ValueError("The 'mods' input expects a list of (RefMod, strength) pairs.")
        for index, row in enumerate(batch, 1):
            if not isinstance(row, (list, tuple)) or len(row) != 2:
                raise ValueError(f"RefMod entry {index}: expected a (RefMod, strength) pair.")
            value, strength = row
            if type(strength) not in (int, float) or not 0 <= strength <= 1:
                raise ValueError(f"RefMod entry {index}: strength must be a number from 0 to 1.")
            if strength == 0:
                continue
            if len(entries) >= MAX_COMPONENTS:
                raise ValueError(f"The 'mods' input exceeds {MAX_COMPONENTS} active components.")
            key = id(value)
            if key not in loaded:
                try:
                    source_id, mod, warning = _external_mod(value, roots, vae, audio_vae)
                except (ValueError, OSError, RuntimeError) as error:
                    raise ValueError(f"RefMod entry {index}: {error}") from error
                loaded[key] = source_id, mod
                if warning:
                    warnings.append(warning)
            source_id, mod = loaded[key]
            copies[source_id] += 1
            entries.append(component(source_id, copies[source_id], mod, strength))
    return Stack(tuple(entries)), warnings


def summary(stack: Stack) -> str:
    entries = stack.entries
    if not entries:
        return "No active RefMods."
    picked = {one.mod.pair_id or one.source_id for one in entries}
    tokens = sum(one.mod.tokens for one in entries)
    channels = len({one.source_id for one in entries})
    copies = len(entries) - channels
    header = f"{len(picked)} RefMod(s), {channels} active channel(s), {copies} extra copies, {tokens:,} tokens"
    return "\n".join([header, *(refmods.summary(one.mod) for one in entries)])


def view_notes(stack: Stack) -> list[str]:
    missing = {}
    for entry in stack.entries:
        mod = entry.mod
        if mod.view is None:
            socket = "audio_vae" if mod.kind == refmods.AUDIO_KIND else "vae"
            missing.setdefault((mod.name, socket), f"'{mod.name}': connect '{socket}' to preview its {mod.channel}.")
    return list(missing.values())


def ui(stack: Stack, state: str | None = None) -> dict:
    """Small execution previews shared by copies and restored with Comfy's node cache."""
    from . import previews

    sources = {}
    records = []
    for one in stack.entries:
        mod = one.mod
        if one.source_id not in sources:
            thumbs = {}
            try:
                if mod.pictures is not None:
                    thumbs = previews._of_image(mod.pictures)
                elif mod.sound is not None:
                    thumbs = previews._of_audio(mod.sound)
            except Exception:
                # A thumbnail is optional, including when the media codec is absent.
                previews.log.debug("Could not preview RefMod %s", mod.name, exc_info=True)
            sources[one.source_id] = {**thumbs, "kind": mod.kind}
        records.append({
            "slot": one.slot, "source": one.source_id, "name": mod.name,
            "kind": mod.kind, "copy": one.copy, "strength": mod.strength,
            "library_name": one.library_name, "has_view": mod.view is not None,
            "has_description": bool(mod.voice if mod.kind == refmods.AUDIO_KIND else mod.appearance),
        })
    return {UI_KEY: [{"version": VERSION, "state": state, "entries": records, "previews": sources}]}
