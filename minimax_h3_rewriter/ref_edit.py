"""Single-prompt Ref2VA edits, following LightX2V's h3-video-edit guide."""

from . import checks
from .progress import refuse

STANDARD = "Standard"
MOTION = "Motion Transfer"
REPLACE = "Character Replacement"
MODES = (STANDARD, MOTION, REPLACE)
TOOLTIP = (
    "Ref2VA only. Motion Transfer keeps the pictured scene and follows Video 1's actions. "
    "Character Replacement keeps Video 1's scene and replaces selected performers. "
    "Both need a video and at least one image."
)


def input_spec():
    return list(MODES), {"default": STANDARD, "tooltip": TOOLTIP}


def input_socket():
    from comfy_api.latest import io

    return io.Combo.Input("edit_mode", options=list(MODES), default=STANDARD,
                          optional=True, socketless=True, tooltip=TOOLTIP)


def instructions(task, mode, roles, node_id, *, block="", text_only=False):
    """Use the same roles and numbering the writer sees, including preceding captions."""
    if mode == STANDARD or checks.normalize(task) != "ref2va":
        return ""
    if mode not in MODES:
        refuse(node_id, "Unknown Ref2VA edit mode. Select a mode on the node.")

    active = set(roles)
    for match in checks.ASSET_LINE.finditer(block or ""):
        role = match.group(1).capitalize()
        if role != "Video" or match.group(2) == "1":
            active.add(role)
    if "Video" not in active or not active.intersection({"Picture", "Subject"}):
        if text_only:
            refuse(node_id, f"{mode}: describe the driving clip and the target image in "
                   "'reference_assets', on separate lines starting with 'Video 1:' and 'Picture 1:'.")
        refuse(node_id, f"{mode} needs an enabled video and at least one image. "
               "Enable a Video and a Picture or Subject, or choose Standard.")

    if mode == MOTION:
        direction = (
            "Begin summary with [reference generation]. Keep the cast, setting, lighting and "
            "composition from the images. Define the pictured setting as a subject. Treat the "
            "source performer as part of <Video 1>, not a separate target subject. Use "
            "attribute_transfer for the performer's path, gestures, timing and pauses. Transfer camera "
            "movement only if requested."
        )
    else:
        direction = (
            "Begin summary with [video editing + reference generation] The target video is an "
            "edited version of <Video 1>. Mark the video partially_preserved. Keep its location, "
            "lighting, camera, cuts, performance, props and bystanders. Replace only the specified "
            "performers with the pictured characters, including build, hair and clothing."
        )
    return (
        f"Ref2VA edit: {mode}. {direction}\n"
        "Write one finished scene using the six Ref2VA sections. In subject_definitions map "
        "each pictured subject to a stable role in the clip. Keep identities fully_preserved "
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
