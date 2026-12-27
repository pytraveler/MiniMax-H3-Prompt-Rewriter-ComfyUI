"""Ref2VA edit directions and picture bindings for single prompts and windows."""

from dataclasses import dataclass
import json

from . import checks
from .progress import refuse

STANDARD = "Standard"
MOTION = "Motion Transfer"
REPLACE = "Character Replacement"
SUBJECT = "Subject Replacement"
REMAKE = "Creative Remake"
# Both choices share a UI mode. Keep the existing workflow value for picture clothing.
KEEP_CLOTHING = "Character Replacement (clothing from video)"
MODES = (STANDARD, MOTION, REPLACE, SUBJECT, REMAKE, KEEP_CLOTHING)
TOOLTIP = (
    "Ref2VA only. Motion Transfer keeps the pictured scene and follows Video 1's actions. "
    "Character Replacement takes clothing from the picture by default. "
    "Choose From video to keep each original outfit. "
    "Subject Replacement changes selected objects, outfits, people or places. "
    "Creative Remake restages the action with new subjects. Each edit needs Video 1 and an image."
)

_PLAN = {
    MOTION: "Keep the pictured scene and cast. Transfer the driver's motion and timing.",
    REPLACE: "Keep the video scene and performance. Use the pictured characters and their clothing.",
    KEEP_CLOTHING: "Keep the scene, performance and each original outfit from Video 1. Change only character identities.",
    SUBJECT: "Replace only the named targets. Keep the driver's timing, cuts, contacts and everything else.",
    REMAKE: "Restage the driver's hook, transitions and payoff with the pictured subjects, cast and set.",
}


def input_spec():
    return list(MODES), {"default": STANDARD, "tooltip": TOOLTIP}


def input_socket():
    from comfy_api.latest import io

    return io.Combo.Input("edit_mode", options=list(MODES), default=STANDARD,
                          optional=True, socketless=True, tooltip=TOOLTIP)


@dataclass(frozen=True)
class Binding:
    subject: int
    name: str
    pictures: tuple[int, ...]


def _typed(block):
    return [(m[1].capitalize(), int(m[2])) for m in checks.ASSET_LINE.finditer(block or "")]


def bindings(task, layout, pairs, node_id, *, block=""):
    """Resolve slot names after filtering and ordering. Never merge the actual media."""
    if checks.normalize(task) != "ref2va":
        return ()
    try:
        state = json.loads(layout or "{}")
    except (ValueError, TypeError):
        return ()
    names = state.get("subjects") if isinstance(state, dict) else None
    if not names:
        return ()
    if not isinstance(names, dict):
        refuse(node_id, "Open Subjects and check the picture assignments.")

    typed = _typed(block)
    pictures = {n for role, n in typed if role == "Picture"}
    sources = [(f"picture_{n}", n) for n in sorted(pictures)]
    last = max(pictures, default=0)
    reserved = max((n for role, n in typed if role == "Subject"), default=0)
    for slot, role in pairs:
        if role == "Picture":
            last += 1
            sources.append((slot, last))
        elif role == "Subject":
            reserved += 1

    groups = {}
    for slot, number in sources:
        name = names.get(slot, "")
        if not isinstance(name, str) or len(name) > 120 or any(c in name for c in "<>\r\n\0"):
            refuse(node_id, f"{slot}: use a short subject name without tags in Subjects (up to 120 characters).")
        if name.strip():
            groups.setdefault(name.strip(), []).append(number)
    return tuple(Binding(i, name, tuple(views)) for i, (name, views) in enumerate(groups.items(), reserved + 1))


def with_bindings(prompt, groups, mode, *, planning=False):
    """Keep user names in the user turn, including when a custom guide is selected."""
    if not groups or not prompt.strip():
        return prompt
    lines = ["Keep these subject identities across all shots and windows." if planning else
             "Mandatory opening lines of subject_definitions. Copy these numbers exactly. "
             "Sampled video frames do not count as pictures."]
    for group in groups:
        pictures = " and ".join(f"<Picture {number}>" for number in group.pictures)
        lines.append(f"<Subject {group.subject}> is {group.name} from {pictures}.")
    if mode in (REPLACE, KEEP_CLOTHING, SUBJECT):
        lines.append("<Video 1> is the scene to be edited.")
    elif mode == REMAKE:
        lines.append("<Video 1> supplies camera movement, timing and transitions.")
    elif mode == MOTION:
        lines.append("<Video 1> supplies motion and timing.")
    lines.append("Treat multiple views of one subject as one identity. Use other free numbers for additional subjects.")
    return extend(prompt, "\n".join(lines))


def clothing_hint(mode, ref):
    """Distinguish a replacement's identity from the outfit on the original performer."""
    if mode == REPLACE:
        if ref.role == "Video" and ref.index == 1:
            return "Source scene and performance. Replace the selected performers in place, including their outfits."
        if ref.role in ("Picture", "Subject"):
            return "Replacement character and clothing. Use this appearance and outfit for the selected performer."
    if mode == KEEP_CLOTHING:
        if ref.role == "Video" and ref.index == 1:
            return "Clothing source. Preserve the outfit shown here, including its exact color and accessories."
        if ref.role in ("Picture", "Subject"):
            return "Character identity only. Use the face, hair and build. Ignore this outfit."
    return ""


def instructions(task, mode, roles, node_id, *, block="", text_only=False, planning=False):
    """Use the same roles and numbering the writer sees, including preceding captions."""
    if mode == STANDARD or checks.normalize(task) != "ref2va":
        return ""
    if mode not in MODES:
        refuse(node_id, "Unknown Ref2VA edit mode. Select a mode on the node.")

    active = set(roles)
    active.update(role for role, number in _typed(block) if role != "Video" or number == 1)
    if "Video" not in active or not active.intersection({"Picture", "Subject"}):
        if text_only:
            refuse(node_id, f"{mode}: describe the driving clip and the target image in "
                   "'reference_assets', on separate lines starting with 'Video 1:' and 'Picture 1:'.")
        refuse(node_id, f"{mode} needs an enabled video and at least one image. "
               "Enable a Video and a Picture or Subject, or choose Standard.")

    if planning:
        return f"Edit mode: {mode}. {_PLAN[mode]}"
    if mode == MOTION:
        direction = (
            "Begin summary with [reference generation]. Keep the cast, setting, lighting and "
            "composition from the images. Define the pictured setting as a subject. Treat the "
            "source performer as part of <Video 1>, not a separate target subject. Use "
            "attribute_transfer for the performer's path, gestures, timing and pauses. Transfer camera "
            "movement only if requested."
        )
    elif mode in (REPLACE, KEEP_CLOTHING):
        clothing = (
            "Take the face, hair and build from the picture. Keep each original outfit from <Video 1>, "
            "including its colors, materials and accessories. Ignore clothing in the picture."
            if mode == KEEP_CLOTHING else
            "Take the face, hair, build and clothing from the picture. Keep the same number of people as in "
            "<Video 1>. Describe only the final cast. Each replacement takes the original's place in every shot."
        )
        direction = (
            "Begin summary with [video editing + reference generation] The target video is an "
            "edited version of <Video 1>. Mark the video partially_preserved. Keep its location, "
            "lighting, camera, cuts, performance, props and bystanders. Replace only the specified "
            f"performers with the pictured characters. {clothing}"
        )
    elif mode == SUBJECT:
        direction = (
            "Begin summary with [video editing + reference generation]. Mark <Video 1> partially_preserved. "
            "Replace only the requested products, clothing, accessories, people or locations. "
            "Describe each target's owner, shape and appearance from its first visible frame. "
            "Keep every untargeted element, cut, camera move and contact at its original time. "
            "Track grips, occlusion, reflections and reappearance through close-ups."
        )
    else:
        direction = (
            "Begin summary with [reference generation]. Mark <Video 1> attribute_transfer. "
            "Use the pictured products, cast and set. Recreate the driver's hook, pace, camera path, "
            "transition mechanisms, effects and payoff. Adapt the actions to the new subjects. "
            "Describe their position and state at the start and end of each shot."
        )
    return (
        f"Ref2VA edit: {mode}. {direction}\n"
        "Write one finished scene using the six Ref2VA sections. In subject_definitions map "
        "each pictured subject to a stable role in the clip and define what <Video 1> supplies. "
        "Keep identities fully_preserved "
        "through crossings and cuts. Describe observable actions shot by shot, respecting "
        "visibility and reference instructions. Distinguish camera and performer movement. "
        "Keep both sound sections. Only for explicit reuse of a supplied "
        "soundtrack, add ' + audio reuse' inside the summary brackets and mark it fully_copy."
        "\nUse <Picture N> only in subject_definitions. From summary onward refer to the "
        "pictured subjects and setting exclusively by <Subject N>. In detailed_description "
        "aim for 350-500 words grounded in visible details, without inventing cuts or events."
    )


def extend(text, instructions):
    return f"{text}\n\n{instructions}" if instructions else text
