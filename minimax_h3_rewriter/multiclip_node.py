"""Two-pass prompt writing and editable timelines for H3."""

from __future__ import annotations

from pathlib import Path

from . import (guide_prompt, guides, library, memory, multiclip as mc, multiclip_media, nodes,
               ref_edit, refmod_stack as stacks, resident, system_prompts)
from .api_client import ApiError
from .api_contract import ContractError, reference_manifest
from .api_media import MAX_REFERENCES
from .api_multimedia import arrange_references, resolve_clip_sounds_async
from .api_options import resolve_options
from .api_text import AnswerError
from .api_writer import MiniMaxH3ApiUniversalWriter, _cancelled
from .image_gguf import SELECT_MODEL
from .multiclip_engine import API, LOCAL, Session
from .progress import NodeProgress, refuse
from .references import SLOTS_TYPE, slot_bundle

NODE = "MiniMaxH3MultiClipWriter"
BRIDGE = "MiniMaxH3LongMediaPlan"
CAMERA = "Leave all camera, lens, framing and shot movement instructions to LongMedia Cameras."
TEXTS = ("storyboard", "global_prompt", "multiclip_prompt", "window_prompts", "report")


def _has_longmedia():
    try:
        import folder_paths
        for folder in folder_paths.get_folder_paths("custom_nodes"):
            root = Path(folder)
            if root.is_dir() and any("longmedia" in p.name.lower() and not p.name.endswith(".disabled")
                                     and (p / "nodes.py").is_file() for p in root.iterdir()):
                return True
    except (ImportError, OSError, AttributeError, KeyError):
        pass
    return False


def _result(board, assets, target, source, session=None):
    spans = mc.edited_spans(board, target)
    report = {"source": source, "target": target, "requests": session.requests if session else 0,
              "frames_24fps_exclusive_end": spans, "seconds": spans[-1][1] / mc.FPS,
              "notes": list(dict.fromkeys(session.notes)) if session else []}
    return (*mc.export(board, target), mc.encode(report), _bundle(assets))


def _bundle(assets):
    return slot_bundle((x.spec.slot, x.spec.role, x.handed, x.spec.clip_audio) for x in assets)


class MiniMaxH3MultiClipWriter(MiniMaxH3ApiUniversalWriter):
    DESCRIPTION = (
        "Plan a continuous story, then write one H3 prompt per clip. Generate costs one outline plus "
        "one call per clip, with optional API repairs. LightX2V derives the count from Video 1 at 24 fps. "
        "Use edited exports without a model. Regenerate clip rewrites only the selected card."
    )
    RETURN_TYPES = ("STRING",) * len(TEXTS) + (SLOTS_TYPE,)
    RETURN_NAMES = TEXTS + ("references",)

    @classmethod
    def INPUT_TYPES(cls):
        base = super().INPUT_TYPES()
        del base["hidden"]["extra_pnginfo"]  
        required = base["required"]
        del required["max_tokens"]
        required.update({
            "target": (mc.TARGETS, {"tooltip": "Planner uses a JSON array. Use 0.4.40 for legacy clip_N headings. LightX2V uses the full driving video."}),
            "action": ([mc.GENERATE, mc.EDITED, mc.REDO], {"tooltip": "Use Edit storyboard to apply changes or choose one clip to rewrite."}),
            "duration": ("FLOAT", {"default": 15., "min": 2., "max": 600., "step": 0.1,
                                   "tooltip": "Total requested seconds before LongMedia alignment. Ignored for LightX2V and edited boards."}),
            "clips": ("INT", {"default": 2, "min": 2, "max": 16}),
            "backend": ([LOCAL, API],),
            "writer_model": ([SELECT_MODEL] + nodes.writer_choices(), {"tooltip": "GGUF for text and descriptions."}),
            "caption_model": ([SELECT_MODEL] + nodes.captioner_choices(), {"tooltip": "Vision GGUF with projector for native pictures or video. Supply audio descriptions via + instr."}),
        })
        optional = base["optional"]
        optional["bypass"] = ("BOOLEAN", {"default": False, "tooltip": "Pass raw text through storyboard and multiclip_prompt. No model calls."})
        optional["repeat_last"] = ("BOOLEAN", {"default": False, "tooltip": "Export a kept or saved storyboard. With no saved result the current action runs."})
        optional["system_prompt"] = ("STRING", {"default": "", "multiline": True, "tooltip": "Optional full replacement for the clip writing guide. The outline always uses its JSON contract."})
        for key in ("validation", "response_format", "temperature", "timeout_seconds", "repair_once",
                    "auto_download_guide", "video_sample_seconds", "video_max_seconds", "audio_sample_rate"):
            del optional[key]
        optional.update({
            "board": ("STRING", {"default": "", "multiline": True, "tooltip": "Edited storyboard JSON for Use edited or Regenerate clip."}),
            "clip_index": ("INT", {"default": 1, "min": 1, "max": mc.MAX_WINDOWS}),
            "external_cameras": ("BOOLEAN", {"default": False, "tooltip": CAMERA}),
            "keep_model_loaded": ("BOOLEAN", {"default": False}),
            "local_options": (nodes.OPTIONS_TYPE, {"tooltip": "Rewriter Options for Local GGUF."}),
        })
        return base

    @classmethod
    def VALIDATE_INPUTS(cls, writer_model=None, caption_model=None, profile_id=None):
        # Dynamic list labels and newly created profiles may differ from the initial schema.
        unused = (None, "", SELECT_MODEL)
        return nodes.named_verdicts(
            ("writer_model", True if writer_model in unused else nodes.valid_writer(writer_model)),
            ("caption_model", True if caption_model in unused else nodes.valid_captioner(caption_model)),
        )

    async def execute(self, **kwargs):
        try:
            result = await self._write(**kwargs)
            if kwargs.get("bypass"):
                return result
            redone = kwargs.get("action") == mc.REDO and not kwargs.get("repeat_last")
            return {"ui": {"mmx_storyboard": [result[0]], "mmx_redone": [redone]}, "result": result}
        except (ContractError, AnswerError) as error:
            refuse(kwargs.get("unique_id"), str(error))
        except ApiError as error:
            if error.code == "cancelled":
                from comfy import model_management
                model_management.throw_exception_if_processing_interrupted()
            raise

    async def _write(self, target, task, prompt, duration, clips, resolution, backend, action=mc.GENERATE,
                     writer_model="", caption_model="", profile_id="", model="", unique_id=None,
                     reference_layout="{}", reference_instructions="{}", reference_descriptions="{}",
                     refmod_stack=None, image_max_side=1024, video_max_frames=8, batch_video_fps=24.,
                     audio_max_seconds=30., media_mode="native", options=None, local_options=None,
                     edit_mode=ref_edit.STANDARD, external_cameras=False, keep_model_loaded=False, seed=-1,
                     system_prompt="", board="", clip_index=1, library_pick="", repeat_last=False, bypass=False,
                     **references):
        if target not in mc.TARGETS or action not in (mc.GENERATE, mc.EDITED, mc.REDO) or backend not in (LOCAL, API):
            raise ContractError("Select a MultiClip target, action and backend.")
        supplied = stacks.expand(references, refmod_stack, reference_layout, task == guide_prompt.REF_MODE)
        assets = () if task == "T2VA" else arrange_references(
            supplied, reference_layout, reference_instructions, reference_descriptions)
        stacks.check_limits(((x.spec.slot, x.spec.role) for x in assets), unique_id, MAX_REFERENCES)
        if bypass:
            return (prompt, "", prompt, "", mc.encode({"source": "bypass", "requests": 0}), _bundle(assets))
        given = dict(task=task, prompt=prompt, duration=duration, target=target, clips=clips, resolution=resolution,
                     backend=backend, edit_mode=edit_mode, keep_model_loaded=keep_model_loaded if backend == LOCAL else None)
        auto = target == mc.WINDOWS
        if repeat_last:
            _, saved = library.picked(library_pick, True, NODE, 1, unique_id,
                                      having=[x.spec.kind for x in assets], keep_loaded=given["keep_model_loaded"])
            kept = None if saved is not None else memory.repeat(unique_id, NODE, True, given)
            if saved is not None or kept:
                value = mc.read_board(saved if saved is not None else kept[0], for_windows=auto)
                return _result(value, assets, target, "library" if saved is not None else "session")
        progress = NodeProgress(unique_id)
        redo = clip_index if action == mc.REDO else 0
        if action == mc.REDO and (type(redo) is not int or redo < 1):
            raise ContractError("Select a clip to regenerate.")
        if action != mc.GENERATE:
            value = mc.read_board(board, for_windows=auto, redo=redo)
            spans = mc.edited_spans(value, target)
            if not redo:
                result = _result(value, assets, target, action)
                memory.keep(unique_id, NODE, (result[0],), given, plain_text=True)
                return result
        if not prompt.strip():
            raise ContractError("Describe the story in prompt.")
        if auto and task != "Ref2VA":
            raise ContractError("LightX2V Windows requires Ref2VA and a driving video.")
        assets = await resolve_clip_sounds_async(assets, cancelled=_cancelled)
        reference_manifest(task, tuple(x.spec for x in assets))
        edit = ref_edit.instructions(task, edit_mode, (a.spec.role for a in assets), unique_id)
        bindings = ref_edit.bindings(task, reference_layout, ((a.spec.slot, a.spec.role) for a in assets), unique_id)
        camera = CAMERA if external_cameras else ""
        opts = resolve_options(options if backend == API else None, batch_video_fps=batch_video_fps)
        local = {**nodes.DEFAULT_OPTIONS, **(local_options or {})}
        driver = None
        if auto or edit:
            driver = await multiclip_media.driver(assets, opts.batch_video_fps, _cancelled)
        if action == mc.GENERATE:
            spans = mc.schedule(target, duration, clips, driver.frames if driver else None)
        if driver and (spans[-1][1] > driver.frames or auto and spans != mc.windows(driver.frames)):
            raise ContractError("Storyboard timing does not match Video 1. Generate a new plan or shorten the clips.")
        if driver and media_mode == "native" and any(
                (end - start) / mc.FPS > min(15, opts.video_max_seconds) for start, end in spans):
            raise ContractError("Each driving interval must fit the video sample limit (at most 15 s). Increase clips.")
        custom = system_prompts.resolve(system_prompt, opts.system_prompt_file if backend == API
                                        else local.get(system_prompts.FIELD, ""), unique_id)
        session = Session(backend, profile_id, model, opts, local, writer_model, caption_model, seed,
                          keep_model_loaded, resolution, task, media_mode, image_max_side, video_max_frames,
                          audio_max_seconds, progress, unique_id)

        def interval(i):
            return driver.slice(assets, spans[i]) if driver and media_mode == "native" else assets

        guide = "" if custom else guides.text(guide_prompt.GUIDE_FOR_MODE[task],
                                               opts.auto_download_guide if backend == API else local["auto_download"],
                                               progress)
        if media_mode == "descriptions" and driver:
            session.notes.append("Timing follows Video 1. Only the supplied descriptions were sent for all windows.")
        if target in (mc.PLANNER, mc.LEGACY):
            session.notes.append("Planner imports text only. Match its card count and durations or use the LongMedia Plan bridge.")
        try:
            if not redo:
                progress.text(f"Planning {len(spans)} clips", force=True)
                instruction, request = mc.outline_request(prompt, spans, camera)
                if edit:
                    request += "\n" + ref_edit.instructions(task, edit_mode, (a.spec.role for a in assets),
                                                            unique_id, planning=True)
                request = ref_edit.with_bindings(request, bindings, edit_mode, planning=True)
                if driver:
                    request += ("\nOnly the opening interval is sampled for this plan. Do not extrapolate new events "
                                "from it. Respect the user's motion cues and leave unseen actions to Video 1.")
                raw = await session.ask(interval(0), request, instruction, (spans[0][1] - spans[0][0]) / mc.FPS,
                                        planning=True)
                value = mc.outline(raw, spans)
            for i in ([redo - 1] if redo else range(len(spans))):
                progress.text(f"Writing clip {i+1} of {len(spans)}", force=True)
                clip = value["clips"][i]
                instruction = custom or guide_prompt.system_prompt(guide, task, clip["duration"])
                instruction = ref_edit.extend(ref_edit.extend(instruction, edit), camera)
                if not custom:
                    names = ", ".join(guide_prompt.FIELDS_FOR_MODE[task])
                    instruction += "\nInclude all required headings in this order: " + names + "."
                request = mc.clip_request(prompt, value, spans, i, target, driver is not None)
                if driver:
                    request += "\nThe current video interval takes precedence over any speculative storyboard action."
                request = ref_edit.with_bindings(request, bindings, edit_mode)
                clip["prompt"] = await session.ask(interval(i), request, instruction, clip["duration"], bindings=bindings,
                                                   last=bool(redo or i + 1 == len(spans)))
            result = _result(value, assets, target, action, session)
        finally:
            if backend == LOCAL and not keep_model_loaded:
                resident.settle(False)
        memory.keep(unique_id, NODE, (result[0],), given, references=session.previews, plain_text=True)
        progress.finish(f"{len(spans)} clips ready. {session.requests} model calls.")
        return result


NODE_CLASS_MAPPINGS = {
    "MiniMaxH3MultiClipWriter": MiniMaxH3MultiClipWriter,
    "MiniMaxH3LongMediaPlan": mc.MiniMaxH3LongMediaPlan,
}
NODE_DISPLAY_NAME_MAPPINGS = {NODE: "MiniMax-H3 MultiClip Writer", BRIDGE: "MiniMax-H3 LongMedia Plan"}
if not _has_longmedia():
    del NODE_CLASS_MAPPINGS[BRIDGE]
    del NODE_DISPLAY_NAME_MAPPINGS[BRIDGE]
