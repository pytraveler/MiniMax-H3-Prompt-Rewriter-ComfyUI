"""One node for a whole shot: the references, their order, and the rewrite.

Three nodes used to be needed for a full-reference prompt -- one to describe the
assets, one to write from the block they produce, and a different writer again
if the task was Ref2VA rather than a frame task. All three still work and none
of them is going away; but the split was never about the format. It was about
which node happened to hold which widget.

What the split cost is *order*. ``Picture 1`` and ``Picture 2`` are not
interchangeable in FL2VA: one opens the video and the other closes it, and the
only thing deciding which is which was the order the caption node happened to
write them in, which came in turn from which slot each was plugged into. Real,
load-bearing, and nowhere on screen.

Here it is a widget. The strip under the inputs draws one square per connected
reference, in the order the block will be written; drag them and the numbering
follows. That is also how one universal socket keeps all four Ref2VA labels: the
socket says what a reference *is* -- a picture, a clip, a sound -- and the badge
on its square says what it is *for*.

The strip, the task switch and the aspect-ratio picker are drawn by
``web/js/universal_widgets.js`` as HTML rather than on the canvas, which is the
one widget mechanism ComfyUI renders in both the classic canvas and the Nodes
2.0 renderer. Each one takes over an ordinary widget declared here and keeps its
name and its place, so a browser that never loads the script still shows a
dropdown for every one of them and the node still runs.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, replace

from comfy_api.latest import io

from . import (
    aspect,
    candidates,
    checks,
    clip_caption,
    discovery,
    guide_prompt,
    library,
    media,
    memory,
    mtmd_engine,
    previews,
    refmods,
    resident,
    snapshot,
    system_prompts,
)
from . import ref_edit
from . import refmod_stack as stacks
from .constants import (
    RESOLUTIONS,
    duration_options,
)
from .fields import ALL_FIELDS, split_sections
from .nodes import (
    BYPASS_TOOLTIP,
    CAPTION_LENGTHS,
    CATEGORY,
    DEFAULT_OPTIONS,
    INSTRUCTIONS_TOOLTIP,
    OPTIONS_TYPE,
    SYSTEM_PROMPT_TOOLTIP,
    Question,
    _ensure_pair,
    _guided_text,
    _fix_once,
    _report,
    _resolve_captioner_choice,
    caption_question,
    captioner_choices,
    named_verdicts,
    next_index,
    slot_instructions,
    valid_captioner,
    valid_writer,
    writer_choices,
)
from .multi_caption import _check_encoders
from .progress import NodeProgress, announce, refuse
from .prompt_template_omni import FRAME_RATE, effective_duration
from .references import (
    SLOTS_OUTPUT_TOOLTIP,
    SLOTS_TYPE,
    clip_sounds,
    pipeline_notes,
    slot_bundle,
    turn_order,
)

log = logging.getLogger(__name__)

MAX_REFERENCES = 12

TASKS = guide_prompt.ALL_MODES
REF_TASK = guide_prompt.REF_MODE
TEXT_TASK = "T2VA"

PICTURES_FOR_TASK = {"I2VA": 1, "FL2VA": 2, "L2VA": 1}

ROLE_SUBJECT = "Subject"
ROLE_PICTURE = "Picture"
ROLE_VIDEO = "Video"
ROLE_AUDIO = "Audio"

IMAGE_ROLES = (ROLE_PICTURE, ROLE_SUBJECT, ROLE_VIDEO)

FIXED_ROLE = {"video": ROLE_VIDEO, "audio": ROLE_AUDIO}

ROLE_KIND = {ROLE_PICTURE: "image", ROLE_VIDEO: "video", ROLE_AUDIO: "audio"}

DESCRIPTION = (
    "Describes every connected reference and writes the finished MiniMax-H3 prompt, in one "
    "node, for all five tasks. One socket takes an image, a clip or a sound; the strip under "
    "the inputs shows what is connected and in what order, and dragging a square renumbers the "
    "block. A square's badge says what its image is for -- a frame, a subject, or a batch to "
    "read as a clip -- which is how one socket still produces the four labels the Ref2VA guide "
    "allows. No LoRA anywhere: both models are ordinary GGUFs."
)

LAYOUT_TOOLTIP = (
    "The strip's state as JSON -- which squares are switched off, what order they are in, "
    "what each image is being used as, and which clips have their own sound switched on as "
    "well. It is a widget so the arrangement travels with the workflow and through the API; "
    "the interface draws it as squares instead. A slot missing from it is on, in slot order, "
    "and used as a picture, and a clip is silent."
)

REFERENCE_TOOLTIP = (
    "One image, clip or sound per slot; more slots appear as you fill them. What a reference "
    "is used for is set on its square in the strip below, not by which slot it is in -- so "
    "there is no wrong socket to plug into here. A RefMod node's output goes in a slot too: "
    "it is described from its pictures, and handed on as the RefMod."
)

TASK_TOOLTIP = (
    "T2VA: text alone, references ignored. I2VA: one picture, the first frame. L2VA: one "
    "picture, the final frame. FL2VA: two pictures, first and last. Ref2VA: any number of "
    "references the target video reuses, written with the six-section full-reference guide. "
    "Everything but T2VA opens with the alignment line, duration already filled in."
)

REFERENCES_OUTPUT_TOOLTIP = SLOTS_OUTPUT_TOOLTIP + (
    "\n\nA picture whose badge calls it a subject goes after the pictures: the prompt never "
    "calls it <Picture N>, so it must not take a number a picture is using. With a block on "
    "'previous', the labels in that block are counted first and its references are not in "
    "here."
)


@dataclass(frozen=True)
class Asset:
    """One connected, switched-on reference, ready to be described.

    ``sound`` is for a clip whose own sound is a reference as well, which the
    strip's label band switches; it is never set on anything but a VIDEO.

    ``refmod`` is set for a RefMod, and ``value`` is then what it decodes to --
    the picture, clip or sound that is described -- or None when nothing was
    decoded. ``handed`` is what goes on to the generator: the RefMod itself.
    """

    slot: str
    role: str
    kind: str
    value: object
    sound: bool = False
    refmod: object = None

    @property
    def handed(self):
        return self.refmod if self.refmod is not None else self.value


def kind_of(value) -> str:
    """Whether a value arriving on the universal socket is a picture, clip or sound.

    Nothing here needs torch or the video API imported: an IMAGE is a tensor and
    carries a shape, an AUDIO is a mapping holding a waveform -- possibly a lazy
    one, which is why membership is asked rather than the key read -- and a VIDEO
    is neither.
    """
    if hasattr(value, "shape"):
        return "image"
    if hasattr(value, "keys"):
        try:
            if "waveform" in value:
                return "audio"
        except TypeError:
            pass
    return "video"


def _layout_json(raw: str) -> dict:
    """The strip's widget as a mapping, or an empty one for anything unreadable."""
    try:
        parsed = json.loads(raw or "{}")
    except (TypeError, ValueError):
        parsed = {}
    return parsed if isinstance(parsed, dict) else {}


def _layout_names(parsed: dict, key: str) -> list[str]:
    found = parsed.get(key)
    if not isinstance(found, list):
        return []
    return [name for name in found if isinstance(name, str)]


def sounding(raw: str) -> set[str]:
    """The clips whose own sound the strip has switched on as a reference.

    Its own key in the widget, so a workflow saved before it existed reads as
    every clip silent -- which is what those workflows were.
    """
    return set(_layout_names(_layout_json(raw), "sound"))


def layout_of(raw: str) -> tuple[list[str], set[str], dict[str, str]]:
    """The strip's state: display order, switched-off slots, chosen image roles.

    Anything unreadable means the default arrangement, the same way the caption
    node treats a corrupted checkbox map: a broken widget should cost the layout,
    never the run.
    """
    parsed = _layout_json(raw)

    def names(key: str) -> list[str]:
        return _layout_names(parsed, key)

    roles = parsed.get("roles")
    if not isinstance(roles, dict):
        roles = {}
    return (
        names("order"),
        set(names("off")),
        {
            name: role
            for name, role in roles.items()
            if isinstance(name, str) and role in IMAGE_ROLES
        },
    )


def arrange(supplied: dict | None, raw_layout: str) -> tuple[list[Asset], int]:
    """Every connected reference in strip order, plus how many are switched off.

    A slot the strip has never seen -- just plugged in, or connected through the
    API by someone who never opened the graph -- goes after the ones it knows, in
    slot order. So an untouched node still numbers its references the obvious
    way, and the widget only ever overrides that.
    """
    connected = {name: value for name, value in (supplied or {}).items() if value is not None}
    order, off, roles = layout_of(raw_layout)
    heard = sounding(raw_layout)

    named = stacks.ordered_slots(connected, order)

    assets: list[Asset] = []
    skipped = 0
    for name in named:
        if name in off:
            skipped += 1
            continue
        value = connected[name]
        if refmods.is_refmod(value):
            assets.append(_refmod_asset(name, value, roles.get(name)))
            continue
        kind = kind_of(value)
        role = FIXED_ROLE.get(kind) or roles.get(name, ROLE_PICTURE)
        sound = kind == "video" and name in heard
        assets.append(Asset(name, role, kind, value, sound))
    return assets, skipped


def _refmod_asset(name: str, mod, chosen: str | None) -> Asset:
    """A RefMod's square: its kind from the file, its badge only where that is free.

    The generator calls a RefMod what its file says it is, so the label has to
    say the same. A clip or a stack of photos is a ``<Video N>`` and a voice an
    ``<Audio N>`` whatever the badge reads; a picture may still be a subject,
    which the generator numbers as a picture too, but never a clip. Its own
    sound is never counted: a RefMod carries none.
    """
    role = FIXED_ROLE.get(mod.kind)
    if role is None:
        role = chosen if chosen == ROLE_SUBJECT else ROLE_PICTURE
    return Asset(name, role, mod.kind, mod.view, False, mod)


def _with_saved(question: Question | None, mod) -> Question | None:
    """A slot's own question, with what a RefMod's file says of it after it."""
    saved = refmods.hint(mod)
    if not saved:
        return question
    if question is None:
        return Question(saved, True)
    return Question(f"{question.text} {saved}", question.add)


def refuse_unseen(assets: list[Asset], node_id=None) -> None:
    """Stop before any weights move if a RefMod has nothing to describe it from.

    A voice that was never decoded can still be written from the description
    saved with it; a look with no pictures cannot be written from anything.
    """
    for asset in assets:
        if asset.refmod is not None:
            problem = refmods.unseen(asset.slot, asset.refmod, saved_ok=True)
            if problem:
                refuse(node_id, problem)


def refuse_mismatch(task: str, assets: list[Asset], node_id=None) -> None:
    """Stop before any weights move if the task and the strip disagree.

    Every message names the strip rather than the sockets, because the strip is
    where the fix is: a reference that is in the way is switched off or given a
    different badge, not unplugged. Each one is also said as a toast on the way
    out, since a refusal that only reaches the console is a run that looks like
    it failed for no reason.
    """
    if task == REF_TASK:
        if not assets:
            refuse(
                node_id,
                "Ref2VA writes about reference assets the target video reuses, so it needs at "
                "least one. Connect an image, a clip or a sound and switch its square on in the "
                "strip -- or pick a task that writes from text alone.",
            )
        counts = {}
        for asset in assets:
            counts[asset.role] = counts.get(asset.role, 0) + 1
        too_many = checks.over_capacity(task, counts)
        if too_many:
            listed = "; and ".join(
                f"{count} {word.lower()}(s) where {task} takes {allowed}"
                for word, count, allowed in too_many
            )
            refuse(
                node_id,
                f"The strip has {listed}. H3 has nowhere to put the extra ones, so "
                f"switch those squares off -- or, for a picture, click its badge to "
                f"call it a subject, which is counted separately.",
            )
        return

    wanted = PICTURES_FOR_TASK[task]
    pictures = [asset for asset in assets if asset.role == ROLE_PICTURE]
    if len(pictures) == wanted:
        return

    if len(pictures) > wanted:
        refuse(
            node_id,
            f"{task} is written from {wanted} picture(s), and the strip has {len(pictures)}. "
            f"Switch the extra squares off, or click a badge to call one a subject or a clip: "
            f"those are reference material rather than frames, and they are not counted here.",
        )
    refuse(
        node_id,
        f"{task} is written from {wanted} picture(s), and the strip has {len(pictures)}. "
        f"Connect the missing image, switch its square back on, or click a badge to turn a "
        f"subject back into a picture.",
    )


def refuse_deaf(sounds: dict, mmproj_path=None, clip=None, node_id=None) -> None:
    """Stop before any weights move if a clip's sound is on and the captioner cannot hear.

    The sound would otherwise reach the block as a label with nothing after it,
    and the writer would be told a sound exists and not what it is. The fix is
    named both ways, because either is right: a captioner that hears, or the
    clip's sound switched back off.
    """
    if not sounds:
        return
    if clip is not None:
        if clip_caption.capabilities(clip)["audio"]:
            return
        deaf = "the model on 'clip' has no audio path"
    else:
        if discovery.gguf_header(mmproj_path).get("audio"):
            return
        deaf = f"'{os.path.basename(mmproj_path)}' was built without an audio encoder"
    listed = ", ".join(f"'{slot}'" for slot in sounds)
    refuse(
        node_id,
        f"The sound of {listed} is switched on, and {deaf}, so nothing could describe it. "
        f"Pick a captioner whose label lists 'audio', or click the clip's label band in "
        f"the strip to switch its sound off.",
    )


def in_turn(assets: list[Asset], sounds: dict) -> list[tuple[Asset, Asset | None]]:
    """The assets in the order they are described, a clip's sound in front of it.

    Each step is ``(what is described, the clip it is the sound of)``, the
    second None for everything but a clip's sound. The order is
    ``references.turn_order``'s: it is what makes a clip's sound take the
    ``<Audio N>`` the generator gives it.
    """
    steps: list[tuple[Asset, Asset | None]] = []
    for index, is_sound in turn_order((asset.role, asset.slot in sounds) for asset in assets):
        asset = assets[index]
        if is_sound:
            sound = Asset(f"{asset.slot} (sound)", ROLE_AUDIO, "audio", sounds[asset.slot])
            steps.append((sound, asset))
        else:
            steps.append((asset, None))
    return steps


def partners(steps, block: str) -> dict[str, tuple[object, str]]:
    """For each RefMod whose entry's other half is on the strip: that half and its label.

    The labels are counted here as the description loop counts them, ahead of
    it, because a voice may be described before the look it names.
    """
    taken: dict[str, int] = {}
    labels, held = {}, {}
    for asset, _clip in steps:
        if asset.role not in taken:
            taken[asset.role] = next_index(block, asset.role) - 1
        taken[asset.role] += 1
        labels[asset.slot] = f"{asset.role} {taken[asset.role]}"
        if asset.refmod is not None:
            held[asset.slot] = asset.refmod
    return {
        slot: (held[other], labels[other])
        for slot, other in refmods.halves(held.items()).items()
    }


def within(asset: Asset, frames: int) -> Asset:
    """A frame batch read as a clip, cut to the frames the generator keeps of it.

    MiniMaxH3ReferenceToVideo takes a reference clip's frames as they come and
    drops every one past the length of the video it makes, and LightX2V's runner
    does the same. A description of the rest describes nothing H3 is shown. A
    VIDEO is cut where it is decoded, by ``max_seconds``; this is the same cut
    for a batch, which has no clock and is counted in frames.

    ``frames`` of 0 leaves everything as it came.
    """
    if frames <= 0 or asset.role != ROLE_VIDEO or asset.kind != "image":
        return asset
    shape = getattr(asset.value, "shape", None)
    if shape is None or len(shape) != 4 or int(shape[0]) <= frames:
        return asset
    return replace(asset, value=asset.value[:frames])


def _clip_note(asset: Asset, max_frames: int) -> str:
    """The 'these frames are one clip' sentence, for a batch the badge calls a clip.

    ``mtmd_engine`` writes this itself for a real VIDEO, but an IMAGE batch reaches
    it as pictures and gets no note -- and without one the answer comes back about
    several unrelated photographs rather than about a clip.
    """
    if asset.role != ROLE_VIDEO or asset.kind != "image":
        return ""
    total = int(getattr(asset.value, "shape", [1])[0])
    count = min(total, int(max_frames))
    return mtmd_engine.clip_note(count, 0.0) if count > 1 else ""


class MiniMaxH3UniversalWriter(io.ComfyNode):
    """Caption every reference and write the prompt, for all five tasks."""

    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="MiniMaxH3UniversalWriter",
            display_name="MiniMax-H3 Universal Writer",
            category=CATEGORY,
            description=DESCRIPTION,
            inputs=[
                io.Custom(OPTIONS_TYPE).Input("options", optional=True),
                io.Autogrow.Input(
                    "references",
                    optional=True,
                    tooltip=REFERENCE_TOOLTIP,
                    template=io.Autogrow.TemplatePrefix(
                        input=io.MultiType.Input(
                            "ref",
                            types=[io.Image, io.Video, io.Audio, io.Custom(refmods.TYPE)],
                            tooltip=(
                                "An image or batch of frames, a clip, a sound, or a RefMod. Its "
                                "square appears in the strip as soon as it is connected."
                            ),
                        ),
                        prefix="ref_",
                        min=0,
                        max=MAX_REFERENCES,
                    ),
                ),
                io.Clip.Input(
                    "clip",
                    optional=True,
                    tooltip=(
                        "A multimodal text encoder loaded by 'CLIPLoader' -- Qwen3-VL or "
                        "Gemma-4. Connect it and every reference here is described by that "
                        "model instead of by 'caption_model': it stays loaded between "
                        "references and between runs. Only Gemma-4 E2B, E4B and 12B can hear "
                        "audio. Leave it unconnected and nothing changes."
                    ),
                ),
                io.String.Input(
                    "previous",
                    optional=True,
                    force_input=True,
                    tooltip=(
                        "A reference block from an earlier caption node, if this one is in a "
                        "chain. Its labels are counted, so the references here carry on from "
                        "where it stopped."
                    ),
                ),
                io.String.Input(
                    "reference_layout",
                    default="{}",
                    tooltip=LAYOUT_TOOLTIP,
                ),
                io.Combo.Input(
                    "task",
                    options=list(TASKS),
                    default=TEXT_TASK,
                    tooltip=TASK_TOOLTIP,
                ),
                io.Combo.Input(
                    "resolution",
                    options=list(RESOLUTIONS),
                    default="16:9",
                    socketless=True,
                    tooltip=aspect.PICKER_TOOLTIP,
                ),
                io.MultiType.Input(
                    io.Float.Input(
                        "duration",
                        display_mode=io.NumberDisplay.slider,
                        **duration_options(),
                    ),
                    types=[io.Int],
                ),
                io.String.Input(
                    "prompt",
                    multiline=True,
                    default="",
                    tooltip=(
                        "What the target video should show. For Ref2VA, also how it uses the "
                        "references -- the descriptions say what they are, this says what they "
                        "are for."
                    ),
                ),
                io.Combo.Input(
                    "caption_model",
                    options=captioner_choices(),
                    tooltip=(
                        "The multimodal GGUF that reads the references, with its projector. "
                        "Entries prefixed 'on disk:' are pairs already in your model folders, "
                        "'ollama:' ones come from your Ollama store. "
                        "One model reads every reference here, so it has to cover every kind "
                        "you connected. Unused while 'clip' is connected, or on T2VA."
                    ),
                ),
                io.Combo.Input(
                    "caption_length",
                    options=list(CAPTION_LENGTHS),
                    default="standard",
                    tooltip="How much the captioner is asked to write, for every reference here.",
                ),
                io.Combo.Input(
                    "writer_model",
                    options=writer_choices(),
                    tooltip=(
                        "The language model that writes the finished prompt from the guide. Any "
                        "instruction-following GGUF; the full-reference guide is the longer of "
                        "the two, so a 4B holds the format but a 9B keeps the labels consistent "
                        "across all six sections."
                    ),
                ),
                io.Boolean.Input(
                    "greedy",
                    default=True,
                    tooltip=(
                        "Deterministic decoding. Worth keeping on for small models, which drift "
                        "out of the format when they sample."
                    ),
                ),
                io.Int.Input(
                    "seed",
                    default=42,
                    min=0,
                    max=0xFFFFFFFF,
                    control_after_generate=True,
                ),
                io.Boolean.Input(
                    "keep_model_loaded",
                    default=False,
                    tooltip=(
                        "Keep the writer in VRAM after the rewrite. Leave off when the same GPU "
                        "has to run MiniMax-H3 video generation afterwards."
                    ),
                ),
                io.Int.Input(
                    "max_frames",
                    default=media.DEFAULT_MAX_FRAMES,
                    min=1,
                    max=64,
                    optional=True,
                    tooltip=(
                        "How many frames to take from a batch or a clip, spread evenly. All of "
                        "them would overflow the context and the wall clock."
                    ),
                ),
                io.Int.Input(
                    "context_size",
                    default=mtmd_engine.CONTEXT_FROM_MODEL,
                    min=0,
                    max=131072,
                    step=1024,
                    optional=True,
                    tooltip=(
                        "Context for the captioner. 0 sizes it from the references and the card, "
                        "rather than from a model header that can say 256k and cost tens of GB of "
                        "KV cache. Set a number to say it yourself. The writer sizes its own "
                        "context from the guide."
                    ),
                ),
                io.Boolean.Input(
                    "bypass",
                    default=False,
                    optional=True,
                    tooltip=BYPASS_TOOLTIP,
                ),
                io.String.Input(
                    "reference_instructions",
                    default="{}",
                    optional=True,
                    tooltip=INSTRUCTIONS_TOOLTIP,
                ),
                io.String.Input(
                    "system_prompt",
                    default="",
                    multiline=True,
                    optional=True,
                    tooltip=SYSTEM_PROMPT_TOOLTIP,
                ),
                io.MultiType.Input(
                    io.String.Input(
                        "aspect_ratio",
                        optional=True,
                        default="",
                        tooltip=aspect.TOOLTIP,
                    ),
                    types=[io.String, io.Combo],
                ),
                io.Boolean.Input(
                    "repeat_last",
                    default=False,
                    optional=True,
                    tooltip=memory.REPEAT_TOOLTIP,
                ),
                io.String.Input(
                    "library_pick",
                    default="",
                    optional=True,
                    tooltip=library.PICK_TOOLTIP,
                ),
                stacks.input_socket(),
                ref_edit.input_socket(),
                io.String.Input("candidate_lab", default="", optional=True, dynamic_prompts=False,
                                tooltip=candidates.TOOLTIP),
            ],
            outputs=[
                io.String.Output(display_name="rewritten_prompt"),
                *(io.String.Output(display_name=name) for name in ALL_FIELDS),
                io.String.Output(display_name="reference_assets"),
                io.String.Output(display_name="captions"),
                io.Custom(SLOTS_TYPE).Output(
                    display_name="references", tooltip=REFERENCES_OUTPUT_TOOLTIP
                ),
            ],
            hidden=[io.Hidden.unique_id],
        )

    @classmethod
    def fingerprint_inputs(cls, library_pick="", repeat_last=False, **kwargs):
        """Whether what this node would hand back without running has changed.

        Neither a record edited in the library window nor an answer edited in
        the node's own memory touches a single input, so without this the
        answer would come back out of ComfyUI's execution cache, still saying
        what it said before the edit.
        """
        return library.stamp(library_pick, repeat_last) + memory.stamp(
            getattr(getattr(cls, "hidden", None), "unique_id", None), repeat_last
        )

    @classmethod
    def validate_inputs(cls, caption_model=None, writer_model=None, references=None):
        return named_verdicts(
            ("caption_model", valid_captioner(caption_model)),
            ("writer_model", valid_writer(writer_model)),
        )

    @classmethod
    def check_lazy_status(cls, task, reference_layout="{}", **inputs):
        return stacks.lazy_inputs(inputs, task == REF_TASK, reference_layout)

    @classmethod
    def execute(
        cls,
        task,
        resolution,
        duration,
        prompt,
        caption_model,
        caption_length,
        writer_model,
        greedy,
        seed,
        keep_model_loaded,
        references=None,
        clip=None,
        previous="",
        reference_layout="{}",
        reference_instructions="{}",
        system_prompt="",
        options=None,
        max_frames=media.DEFAULT_MAX_FRAMES,
        context_size=mtmd_engine.CONTEXT_FROM_MODEL,
        bypass=False,
        aspect_ratio=None,
        repeat_last=False,
        library_pick="",
        refmod_stack=None,
        edit_mode=ref_edit.STANDARD,
        candidate_lab="",
    ) -> io.NodeOutput:
        given = dict(locals())
        given.pop("candidate_lab")
        progress = NodeProgress(cls.hidden.unique_id)
        block = (previous or "").strip()
        empty = ("",) * len(ALL_FIELDS)

        supplied = stacks.expand(references, refmod_stack, reference_layout, task == REF_TASK)
        assets, skipped = arrange(supplied, reference_layout)
        stacks.check_limits(((asset.slot, asset.role) for asset in assets), cls.hidden.unique_id)
        given["refmod_stack"] = stacks.id_signature(supplied)
        previews.announce(
            cls.hidden.unique_id,
            ((name, refmods.seen(value)) for name, value in (references or {}).items()),
        )
        handed_on = slot_bundle(
            ()
            if task == TEXT_TASK
            else (
                (item.slot, item.role, item.handed, item.sound and task == REF_TASK)
                for item in assets
            )
        )

        if bypass:
            progress.finish("bypassed")
            return io.NodeOutput((prompt or "").strip(), *empty, block, "", handed_on)

        chosen, saved = library.picked(
            library_pick, repeat_last, "MiniMaxH3UniversalWriter", 1 + len(ALL_FIELDS) + 2,
            cls.hidden.unique_id, having=[item.kind for item in assets],
            keep_loaded=keep_model_loaded,
        )
        if chosen is not None:
            return io.NodeOutput(*chosen, handed_on)
        if saved:
            _head, sections = split_sections(
                saved, guide_prompt.FIELDS_FOR_MODE[task],
                fallback=guide_prompt.BODY_FIELD[task],
            )
            return io.NodeOutput(
                saved,
                *(sections.get(name, "") for name in ALL_FIELDS),
                block,
                "",
                handed_on,
            )

        kept = memory.repeat(
            cls.hidden.unique_id, "MiniMaxH3UniversalWriter", repeat_last, given
        )
        if kept is not None:
            return io.NodeOutput(*kept, handed_on)

        edit = ref_edit.instructions(
            task, edit_mode, (asset.role for asset in assets), progress.node_id, block=block,
        )
        bindings = ref_edit.bindings(task, reference_layout, ((a.slot, a.role) for a in assets),
                                     progress.node_id, block=block)
        prompt = ref_edit.with_bindings(prompt, bindings, edit_mode)
        resolution = aspect.resolve(aspect_ratio, resolution)

        settings = dict(DEFAULT_OPTIONS)
        if options:
            settings.update(options)
        lab = candidates.plan(candidate_lab, task, duration, resolution,
                              ((a.slot, a.kind, a.role, a.sound) for a in assets if task != TEXT_TASK),
                              edit_mode=edit_mode, layout=(reference_layout, reference_instructions, block))
        using = lab and lab.mode == "use"
        reuse_captions = lab and lab.mode in ("use", "replace")
        if lab and lab.mode in ("use", "review"):
            resident.settle(keep_model_loaded)
        if lab and lab.mode == "review":
            preview = lab.preview(None, 1 + len(ALL_FIELDS) + 3,
                                  references=((a.kind, a.role) for a in assets if task != TEXT_TASK))
            return io.NodeOutput(*preview["result"], ui=preview["ui"])
        if not using:
            system_prompt = system_prompts.resolve(
                system_prompt, settings.get(system_prompts.FIELD, ""), cls.hidden.unique_id,
            )

        if task == TEXT_TASK:
            if assets or block:
                note = (
                    f"T2VA writes from the prompt alone, so "
                    f"{len(assets)} connected reference(s) and any incoming block are ignored"
                )
                log.info("[minimax_h3_rewriter.universal] %s", note)
                progress.text(note, force=True)
                announce(cls.hidden.unique_id, [("warn", note)])
            assets = []
        else:
            refuse_mismatch(task, assets, cls.hidden.unique_id)
            if not reuse_captions:
                refuse_unseen(assets, cls.hidden.unique_id)
            notes = pipeline_notes(
                task, ((asset.slot, asset.role, asset.value) for asset in assets)
            )
            if notes:
                log.warning("[minimax_h3_rewriter.universal] %s", " ".join(notes))
                progress.text("\n".join(notes), force=True)
                announce(cls.hidden.unique_id, [("warn", note) for note in notes])

        sounds = {}
        if task == REF_TASK and not reuse_captions:
            sounds, idle = clip_sounds(assets)
            if idle:
                log.warning("[minimax_h3_rewriter.universal] %s", idle)
                announce(cls.hidden.unique_id, [("warn", idle)])

        captions: list[str] = []
        empty: list[str] = []
        if reuse_captions:
            block = lab.block
            captions = [lab.captions]
        elif assets:
            steps = in_turn(assets, sounds)
            paired = partners(steps, block)
            read = [step for step, _clip in steps if step.value is not None]
            kinds = {step.kind for step in read}
            model_path = mmproj_path = None
            if read and clip is None:
                choice = _resolve_captioner_choice(caption_model)
                if choice.local:
                    model_path, mmproj_path = choice.reference, choice.mmproj
                else:
                    model_path, mmproj_path = _ensure_pair(
                        choice.reference, choice.file, choice.mmproj, "Captioner",
                        settings, progress,
                    )
                refuse_deaf(sounds, mmproj_path=mmproj_path, node_id=cls.hidden.unique_id)
                _check_encoders(mmproj_path, kinds)
            elif read:
                refuse_deaf(sounds, clip=clip, node_id=cls.hidden.unique_id)
                clip_caption.check(clip, kinds)

            asked_for = slot_instructions(reference_instructions)
            target_frames = effective_duration(duration)[0] if task == REF_TASK else 0

            with mtmd_engine.session(
                model_path or "", mmproj_path or "",
                assets=len(read),
                attachments=mtmd_engine.busiest(
                    (step.kind for step in read), int(max_frames)
                ),
                gpu_layers=int(settings["gpu_layers"]),
                n_ctx=int(context_size),
                device=settings["device"],
                backend=settings["llama_backend"],
                auto_download=settings["auto_download"],
                progress=progress,
                thinking=settings["captioner_thinking"],
            ) as batch:
                progress.set_total(len(steps))
                for done, (asset, of_clip) in enumerate(steps):
                    asset = within(asset, target_frames)
                    index = next_index(block, asset.role)
                    progress.update(
                        done,
                        f"{asset.role} {index}: reading {asset.slot} ({done + 1} of {len(steps)})",
                    )

                    question = None if of_clip is not None else asked_for.get(asset.slot)
                    if asset.refmod is not None:
                        question = _with_saved(question, asset.refmod)
                    asked = caption_question(asset.role, caption_length, question)
                    note = _clip_note(asset, max_frames)
                    if note:
                        asked = f"{note}\n\n{asked}"

                    as_image = asset.value if asset.kind == "image" else None
                    as_audio = asset.value if asset.kind == "audio" else None
                    as_video = asset.value if asset.kind == "video" else None

                    if asset.value is None:
                        caption = refmods.saved_caption(asset.refmod)
                    elif clip is not None:
                        caption = clip_caption.describe(
                            clip,
                            instruction=asked,
                            image=as_image,
                            audio=as_audio,
                            video=as_video,
                            max_frames=int(max_frames),
                            seed=int(seed),
                            settings=settings,
                            progress=progress,
                            max_seconds=target_frames / FRAME_RATE,
                        )
                    else:
                        caption = mtmd_engine.describe(
                            model_path=model_path,
                            mmproj_path=mmproj_path,
                            instruction=asked,
                            image=as_image,
                            audio=as_audio,
                            video=as_video,
                            max_frames=int(max_frames),
                            gpu_layers=int(settings["gpu_layers"]),
                            n_ctx=int(context_size),
                            seed=int(seed),
                            greedy=True,
                            max_new_tokens=min(int(settings["max_new_tokens"]), 1024),
                            temperature=float(settings["temperature"]),
                            top_p=float(settings["top_p"]),
                            top_k=int(settings["top_k"]),
                            device=settings["device"],
                            backend=settings["llama_backend"],
                            auto_download=settings["auto_download"],
                            progress=progress,
                            server=batch,
                            thinking=settings["captioner_thinking"],
                            allow_server=False,
                            max_seconds=target_frames / FRAME_RATE,
                        )

                    caption = " ".join(caption.split())
                    if not caption and clip is None:
                        raise RuntimeError(
                            f"{asset.role} {index}: the GGUF captioner returned an empty "
                            "description. Try captioner_thinking off with a supported "
                            "llama-server, or another caption model."
                        )
                    if not caption:
                        empty.append(f"{asset.role} {index} ({asset.slot})")
                        log.warning(
                            "[minimax_h3_rewriter.universal] %s came back with an empty caption",
                            asset.slot,
                        )
                    captions.append(caption)
                    line = caption
                    if of_clip is not None:
                        line = f"(the sound of Video {next_index(block, ROLE_VIDEO)}) {caption}"
                    elif asset.refmod is not None:
                        partner, label = paired.get(asset.slot, (None, ""))
                        line = (refmods.writer_note(asset.refmod, partner, label) + caption).strip()
                    block =f"{block}\n{asset.role} {index}: {line}".strip()

            described = f"{len(steps)} described"
            if skipped:
                described += f", {skipped} switched off"
            if empty:
                silence = (
                    f"nothing came back for {', '.join(empty)}. Those labels are in "
                    f"the block with nothing after them, so the writer has been told an asset "
                    f"exists and not what it is -- try another captioner."
                )
                described = f"WARNING: {silence}\n{described}"
                announce(cls.hidden.unique_id, [("warn", silence)])
            progress.update(len(assets), f"{described}\n{block}")

        material = "" if task == TEXT_TASK else block
        shown = checks.block_kinds(material)
        names = guide_prompt.FIELDS_FOR_MODE[task]
        if using:
            text = lab.items[lab.index]
        else:
            if lab:
                edit = ref_edit.extend(edit, lab.instructions())
            text = _guided_text(
                task, writer_model, prompt, resolution, duration, material,
                greedy, seed, keep_model_loaded, settings, progress, system_prompt, edit,
            )
            if lab:
                preview = lab.preview(text, 1 + len(ALL_FIELDS) + 3, block=block,
                                      captions="\n".join(captions), references=((a.kind, a.role) for a in assets))
                progress.finish("Choose a prompt in Candidate Lab")
                return io.NodeOutput(*preview["result"], ui=preview["ui"])

            text = _fix_once(
                text, progress,
                lambda extra: _guided_text(
                    task, writer_model, prompt + extra, resolution, duration, material,
                    greedy, seed, keep_model_loaded, settings, progress, system_prompt, edit,
                ),
                names, task=task, duration=duration,
                having=shown,
                fallback=guide_prompt.BODY_FIELD[task], settings=settings, bindings=bindings,
            )
        _head, sections = split_sections(text, names, fallback=guide_prompt.BODY_FIELD[task])
        _report(
            progress, text, sections, names,
            task=task, duration=duration,
            having=shown,
            settings=settings, bindings=bindings,
        )

        fields = tuple(sections.get(name, "") for name in ALL_FIELDS)
        outputs = (text,) + fields + (block, "\n".join(captions))
        memory.keep(
            cls.hidden.unique_id, "MiniMaxH3UniversalWriter", outputs, given,
            references=snapshot.take(
                (item.slot, item.kind, item.value, ROLE_KIND.get(item.role, ""))
                for item in assets
            ),
            fields=ALL_FIELDS,
        )
        return io.NodeOutput(*outputs, handed_on)


NODE_CLASS_MAPPINGS = {
    "MiniMaxH3UniversalWriter": MiniMaxH3UniversalWriter,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MiniMaxH3UniversalWriter": "MiniMax-H3 Universal Writer",
}
