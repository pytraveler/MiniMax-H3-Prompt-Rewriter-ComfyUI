"""Select saved looks and voices, and condition each component independently."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

from comfy_api.latest import io

from . import refmod_stack as stacks, refmods
from .nodes import CATEGORY
from .progress import NodeProgress, refuse

STATE = "stack_state"
EMPTY = '{"version":1,"entries":[]}'
ID = re.compile(r"[0-9a-f]{32}\Z")
MAX_PICKS = 64
PRESET_BYTES = 4 << 20
_PRESET_LOCK = Lock()


@dataclass(frozen=True)
class Channel:
    enabled: bool = True
    strength: float = 1.0
    copies: int = 1

    @property
    def active(self):
        return self.enabled and self.strength > 0


@dataclass(frozen=True)
class Pick:
    id: str
    name: str
    enabled: bool
    visual: Channel
    audio: Channel

    def channels(self, item):
        if self.enabled:
            for name, part in item.parts():
                channel = getattr(self, name)
                if channel.active:
                    yield part, channel


def _channel(raw):
    if not isinstance(raw, dict):
        raise ValueError("Invalid RefMod channel settings.")
    enabled = raw.get("enabled", True)
    strength = raw.get("strength", 1.0)
    copies = raw.get("copies", 1)
    if (type(enabled) is not bool or type(strength) not in (float, int) or not 0 <= strength <= 1
            or type(copies) is not int or not 1 <= copies <= stacks.MAX_COMPONENTS):
        raise ValueError(f"Use a strength from 0 to 1 and 1 to {stacks.MAX_COMPONENTS} copies for each channel.")
    return Channel(enabled, strength, copies)


def parse_state(raw: str) -> tuple[Pick, ...]:
    try:
        state = json.loads(raw)
    except (ValueError, TypeError, RecursionError):
        raise ValueError("The RefMod Stack settings are invalid. Reopen the library.") from None
    if not isinstance(state, dict) or type(state.get("version")) is not int or state["version"] != stacks.VERSION:
        raise ValueError("Unsupported RefMod Stack settings version.")
    entries = state.get("entries")
    if not isinstance(entries, list) or len(entries) > MAX_PICKS:
        raise ValueError(f"A RefMod Stack can hold up to {MAX_PICKS} library picks.")
    picks = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid RefMod Stack entry.")
        identity, name = entry.get("id"), entry.get("name")
        enabled = entry.get("enabled", True)
        if (not isinstance(identity, str) or not ID.fullmatch(identity) or identity in picks
                or not isinstance(name, str) or not name.strip() or len(name) > 1024
                or type(enabled) is not bool):
            raise ValueError("Invalid or duplicate RefMod Stack entry.")
        picks[identity] = Pick(identity, name, enabled, _channel(entry.get("visual", {})),
                               _channel(entry.get("audio", {})))
    return tuple(picks.values())


def _selected(picks, library):
    missing = list(dict.fromkeys(
        p.name for p in picks if p.enabled and (p.visual.active or p.audio.active) and p.name not in library
    ))
    if missing:
        raise ValueError("RefMods missing from the library: " + ", ".join(missing)
                         + ". Open the library to replace them or switch their rows off.")
    return [(pick, part, channel) for pick in picks if pick.name in library
            for part, channel in pick.channels(library[pick.name])]


def assemble(picks, library, upstream=None, vae=None, audio_vae=None, node_id=None):
    entries = list(upstream.entries) if upstream is not None else []
    selected = _selected(picks, library)
    if len(entries) + sum(channel.copies for _, _, channel in selected) > stacks.MAX_COMPONENTS:
        raise ValueError(f"A RefMod Stack can hold up to {stacks.MAX_COMPONENTS} components including copies.")
    loaded = {}
    for pick, part, channel in selected:
        if part not in loaded:
            mod = refmods.load_part(pick.name, part)
            refmods.prepare_view(mod, vae, audio_vae)
            loaded[part] = mod
        pair_id = "stack:" + stacks.digest(node_id, pick.id, pick.name)
        mod = replace(loaded[part], name=pick.name, pair_id=pair_id)
        source_id = stacks.digest(pair_id, mod.channel)
        preview_name = pick.name if part.stored or refmods.preview_file(library[pick.name]) else ""
        entries.extend(stacks.component(source_id, copy, mod, channel.strength, preview_name)
                       for copy in range(1, channel.copies + 1))
    return stacks.Stack(tuple(entries))


def presets(path: Path, action="list", name="", state="") -> dict:
    with _PRESET_LOCK:
        try:
            with path.open("rb") as handle:
                body = handle.read(PRESET_BYTES + 1)
        except FileNotFoundError:
            data = {"version": stacks.VERSION, "presets": {}}
        else:
            try:
                data = json.loads(body) if len(body) <= PRESET_BYTES else None
            except (ValueError, RecursionError):
                data = None
            if (not isinstance(data, dict) or data.get("version") != stacks.VERSION
                    or not isinstance(data.get("presets"), dict)):
                raise ValueError("The saved RefMod Stack presets file has an unsupported format.")
        records = data["presets"]
        if action in ("save", "delete"):
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80 or not name.isprintable():
                raise ValueError("Enter a preset name between 1 and 80 characters.")
            name = name.strip()
            if action == "save":
                parse_state(state)
                records[name] = state
            else:
                records.pop(name, None)
            body = json.dumps(data, ensure_ascii=True, indent=2).encode("utf-8")
            if len(body) > PRESET_BYTES:
                raise ValueError("The RefMod Stack preset library is full.")
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = None
            try:
                with NamedTemporaryFile(dir=path.parent, prefix=".refmod-stack-", delete=False) as draft:
                    temporary = Path(draft.name)
                    draft.write(body)
                temporary.replace(path)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
        elif action != "list":
            raise ValueError("Unknown RefMod Stack preset action.")
        return {"ok": True, "version": stacks.VERSION, "presets": records}


class MiniMaxH3RewriterRefModStack(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="MiniMaxH3RewriterRefModStack",
            display_name="MiniMax-H3 RefMod Stack",
            category=CATEGORY,
            description="Pick several saved RefMods for Ref2VA. Set the strength and copies for each "
                        "look and voice, then connect the stack to a writer and its references to "
                        "MiniMax-H3 Reference Encode.",
            inputs=[
                io.String.Input(STATE, default=EMPTY, socketless=True),
                io.Custom(stacks.TYPE).Input(stacks.INPUT, optional=True, tooltip="An earlier stack to prepend."),
                io.Vae.Input("vae", optional=True, tooltip="H3 video VAE for visual RefMods without saved frames."),
                io.Vae.Input("audio_vae", optional=True, tooltip="H3 audio VAE to hear the voices in the writer."),
            ],
            outputs=[io.Custom(stacks.TYPE).Output(display_name=stacks.INPUT),
                     io.String.Output(display_name="summary")],
            hidden=[io.Hidden.unique_id],
        )

    @classmethod
    def fingerprint_inputs(cls, stack_state=EMPTY, **_inputs):
        try:
            picks = parse_state(stack_state)
        except ValueError:
            return stack_state
        library = {item.name: item for item in refmods.stack_listing()}
        return (stack_state, tuple(
            refmods.item_stamp(name, library.get(name)) for name in dict.fromkeys(p.name for p in picks if p.enabled)
        ))

    @classmethod
    def execute(cls, stack_state=EMPTY, refmod_stack=None, vae=None, audio_vae=None):
        from safetensors import SafetensorError

        node_id = cls.hidden.unique_id
        try:
            picks = parse_state(stack_state)
            library = {item.name: item for item in refmods.stack_listing()}
            preview_stamps = {}
            if vae is not None:
                for pick in picks:
                    item = library.get(pick.name)
                    if pick.enabled and pick.visual.active and item and item.visual and not item.visual.stored:
                        preview_stamps[pick.name] = refmods.preview_stamp(item.visual)
            stack = assemble(picks, library, refmod_stack, vae, audio_vae, node_id)
        except (OSError, RuntimeError, ValueError, SafetensorError) as error:
            refuse(node_id, str(error))
        summary = "\n".join([stacks.summary(stack), *stacks.view_notes(stack)])
        NodeProgress(node_id).text(summary, force=True)
        ui = stacks.ui(stack, stack_state)
        previews = ui[stacks.UI_KEY][0]["previews"]
        upstream_count = len(refmod_stack.entries) if refmod_stack is not None else 0
        for entry in stack.entries[upstream_count:]:
            stamp = preview_stamps.get(entry.mod.name)
            if stamp is not None and entry.copy == 1 and entry.mod.decoded:
                refmods.remember_decoded_preview(stamp, previews[entry.source_id].get("thumb"))
        return io.NodeOutput(stack, summary, ui=ui)


NODE_CLASS_MAPPINGS = {"MiniMaxH3RewriterRefModStack": MiniMaxH3RewriterRefModStack}
NODE_DISPLAY_NAME_MAPPINGS = {"MiniMaxH3RewriterRefModStack": "MiniMax-H3 RefMod Stack"}
