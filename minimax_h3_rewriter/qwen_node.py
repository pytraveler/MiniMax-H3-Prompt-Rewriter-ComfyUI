"""Shared full-checkpoint rewriter pipeline and the LightX2V Qwen node."""

from __future__ import annotations

import asyncio
from dataclasses import asdict, replace
from fractions import Fraction
import hashlib
import json
import time

from . import aspect, checks, guide_prompt, guides, library, memory, qwen_engine, qwen_models, qwen_prompt, repair, resident, system_prompts
from .api_contract import ContractError, Generation, make_job, reference_manifest
from .api_multimedia import REFERENCE_TYPES, Transport, arrange_references
from . import ref_edit
from . import refmod_stack as stacks
from .api_text import read_answer
from .api_writer import _announce_previews, _snapshots
from .constants import RESOLUTIONS, duration_widget
from .fields import ALL_FIELDS
from .progress import NodeProgress, announce
from .qwen_options import OPTIONS_TYPE, MiniMaxH3QwenRewriterOptions, resolve_options
from .reasoning import capture
from .references import SLOTS_TYPE, slot_bundle

NODE = qwen_models.NODE
TEXT_OUTPUTS = ("prompt",) + ALL_FIELDS + ("reference_assets", "reasoning", "findings", "report")


def _cancelled():
    from .runner import interrupted
    return interrupted()


async def _worker(function):
    """Cancellation never leaves a model-loading/generation worker behind."""
    operation = asyncio.create_task(asyncio.to_thread(function))
    try:
        return await asyncio.shield(operation)
    except asyncio.CancelledError:
        import comfy.model_management as mm
        mm.interrupt_current_processing(True)
        try:
            await operation
        except BaseException:
            pass
        raise


def _ratio(value, chosen):
    ratio = aspect.resolve(value, chosen)
    left, right = ratio.split(":")
    fraction = (Fraction(left) / Fraction(right)).limit_denominator(1000)
    return f"{fraction.numerator}:{fraction.denominator}"


class FullRewriter:
    """Keep the sockets, reference handling and saved prompt contract identical."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "reference_layout": ("STRING", {"default": "{}"}),
            "task": (list(guide_prompt.ALL_MODES), {"default": "T2VA"}),
            "resolution": (list(RESOLUTIONS), {"default": "16:9", "tooltip": aspect.PICKER_TOOLTIP}),
            "duration": (duration_widget()[0], {**duration_widget()[1], "display": "slider"}),
            "model": (cls.models.model_choices(), {"tooltip": cls.model_tip}),
            "prompt": ("STRING", {"default": "", "multiline": True, "dynamicPrompts": False}),
            "system_prompt": ("STRING", {"default": "", "multiline": True, "tooltip": cls.system_tip}),
            "greedy": ("BOOLEAN", {"default": False}),
            "seed": ("INT", {"default": 0, "min": 0, "max": 2**32 - 1, "control_after_generate": "fixed"}),
            "keep_model_loaded": ("BOOLEAN", {"default": False, "tooltip": "Keep this model in memory. Unload model and ComfyUI Unload Models release it."}),
            "bypass": ("BOOLEAN", {"default": False, "tooltip": "Pass the original prompt and active references through; no download, media decoding or inference."}),
            "repeat_last": ("BOOLEAN", {"default": False, "tooltip": "Reuse this node's last prompt or a library selection without loading a model."}),
            "reference_instructions": ("STRING", {"default": "{}", "multiline": True}),
            "reference_descriptions": ("STRING", {"default": "{}", "multiline": True}),
            "library_pick": ("STRING", {"default": "", "tooltip": library.PICK_TOOLTIP}),
        }, "optional": {
            **{f"ref_{index}": (REFERENCE_TYPES, {"lazy": True, "tooltip": "IMAGE, VIDEO, AUDIO or decoded RefMod. Disable without disconnecting with the input checkbox. Audio requires an explicit description."}) for index in range(12)},
            "options": (cls.options_type,),
            "aspect_ratio": ("STRING", {"forceInput": True, "tooltip": aspect.TOOLTIP}),
            stacks.INPUT: (stacks.TYPE, {"lazy": True, "tooltip": stacks.TOOLTIP}),
            "edit_mode": ref_edit.input_spec(),
        }, "hidden": {"unique_id": "UNIQUE_ID", "extra_pnginfo": "EXTRA_PNGINFO"}}

    RETURN_TYPES = ("STRING",) * len(TEXT_OUTPUTS) + (SLOTS_TYPE,)
    RETURN_NAMES = TEXT_OUTPUTS + ("references",)
    FUNCTION = "execute"
    CATEGORY = "MiniMax-H3"

    @classmethod
    def IS_CHANGED(cls, library_pick="", repeat_last=False, unique_id=None, **_inputs):
        return library.stamp(library_pick, repeat_last) + memory.stamp(unique_id, repeat_last)

    def check_lazy_status(self, task, reference_layout="{}", **inputs):
        if task == "T2VA":
            return []
        from .api_media import _mapping
        layout = _mapping(reference_layout, "reference layout")
        off = layout.get("off", [])
        if not isinstance(off, list):
            raise ValueError("Invalid disabled reference slots.")
        regular = [name for name, value in inputs.items()
                   if name.startswith("ref_") and value is None and name not in off]
        return regular + stacks.lazy_inputs(inputs, task == guide_prompt.REF_MODE, layout)

    @classmethod
    def _validate_model(cls, model, bypass, repeat_last):
        if bypass or repeat_last:
            return True
        try:
            cls.models.resolve(model)
        except ValueError as error:
            return str(error)
        return True

    async def execute(self, reference_layout, task, resolution, duration, model, prompt, system_prompt="",
                      greedy=False, seed=0, keep_model_loaded=False, bypass=False, repeat_last=False,
                      reference_instructions="{}", reference_descriptions="{}", library_pick="",
                      options=None, aspect_ratio=None, unique_id=None, refmod_stack=None, edit_mode=ref_edit.STANDARD,
                      extra_pnginfo=None, **references):
        if task not in guide_prompt.ALL_MODES:
            raise ValueError("Unknown H3 task.")
        if any(type(value) is not bool for value in (greedy, keep_model_loaded, bypass, repeat_last)):
            raise ValueError(f"Invalid {self.writer} writer switches.")
        progress = NodeProgress(unique_id)
        supplied = stacks.expand(references, refmod_stack, reference_layout, task == guide_prompt.REF_MODE)
        assets = () if task == "T2VA" else arrange_references(supplied, reference_layout,
                                                              reference_instructions, reference_descriptions)
        stacks.check_limits(((asset.spec.slot, asset.spec.role) for asset in assets), unique_id, 12)
        if task == guide_prompt.REF_MODE and not assets and not bypass:
            ref_edit.instructions(task, edit_mode, (), unique_id)
            message = ("Ref2VA needs at least one enabled reference. Enable a connected reference "
                       "input or a component of the RefMod Stack.")
            progress.finish(message)
            announce(unique_id, [("warn", message)], kind="refusal")
            raise ContractError(message)
        handed = slot_bundle((one.spec.slot, one.spec.role, one.handed, one.spec.clip_audio) for one in assets)
        manifest = () if bypass and not assets else reference_manifest(task, tuple(one.spec for one in assets))
        reference_text = json.dumps([one.to_dict() for one in manifest], ensure_ascii=False, indent=2)
        if bypass:
            if not isinstance(prompt, str):
                raise ValueError("The original prompt must be text.")
            progress.finish("Bypassed")
            return (prompt,) + ("",) * len(ALL_FIELDS) + (reference_text, "", "",
                    json.dumps({"source": "bypass", "generations": 0, "task": task}), handed)
        settings = self.resolve_options(options)
        ratio = _ratio(aspect_ratio, resolution)
        given = {"model": model, "task": task, "duration": duration, "resolution": ratio,
                 "prompt_file": settings.prompt_file, "options": asdict(settings),
                 "edit_mode": edit_mode,
                 "input_digest": hashlib.sha256(str((prompt, system_prompt, reference_layout,
                                reference_instructions, reference_descriptions,
                                stacks.id_signature(supplied))).encode("utf-8", "replace")).hexdigest()}
        node_type = self.models.NODE
        chosen, saved = library.picked(library_pick, repeat_last, node_type, len(TEXT_OUTPUTS), unique_id,
                                      having=[one.spec.kind for one in assets], keep_loaded=keep_model_loaded)
        kept = None if saved is not None else memory.repeat(unique_id, node_type, repeat_last, given)
        if saved is not None or kept is not None:
            outputs = chosen or kept or (saved,)
            text = outputs[0]
            job = make_job(profile_id=self.writer.lower(), task=task, validation="h3", prompt=prompt or "Reuse a kept prompt.",
                           system_prompt="Reusing a kept prompt.", duration=duration, aspect_ratio=ratio,
                           references=tuple(one.spec for one in assets))
            reading = read_answer(job, text)
            resident.settle(keep_model_loaded)
            report = json.dumps({"source": "library" if saved is not None else "session", "task": task,
                                 "generations": 0, "references": [one.to_dict() for one in manifest]}, indent=2)
            progress.finish("Reused a kept prompt")
            return (reading.text,) + tuple(reading.sections.get(name, "") for name in ALL_FIELDS) + (
                reference_text, "", checks.describe(reading.issues), report, handed)
        edit = ref_edit.instructions(task, edit_mode, (a.spec.role for a in assets), unique_id)
        bindings = ref_edit.bindings(task, reference_layout, ((a.spec.slot, a.spec.role) for a in assets), unique_id)
        system_prompt = system_prompts.resolve(system_prompt, settings.system_prompt_file, unique_id)
        choice = self.models.resolve(model)
        self.validate_choice(choice, task, assets)
        job = make_job(profile_id=self.writer.lower(), task=task, validation="h3",
                       prompt=ref_edit.with_bindings(prompt, bindings, edit_mode),
                       system_prompt=system_prompt or "Guide pending retrieval.",
                       duration=duration, aspect_ratio=ratio, references=tuple(one.spec for one in assets),
                       generation=Generation(settings.max_new_tokens, 0.0 if greedy else settings.temperature, seed))
        qwen_engine.check_support(choice, settings)
        progress.text(f"Preparing {self.writer} references", force=True)
        try:
            transport = await qwen_prompt.prepare(assets, settings, duration, _cancelled, writer=self.writer)
        except ContractError as error:
            progress.finish(str(error))
            announce(unique_id, [("warn", str(error))], kind="refusal")
            raise
        _announce_previews(unique_id, assets, transport)
        if not system_prompt.strip():
            system = await _worker(lambda: self.default_system(task, settings.auto_download, progress))
            job = replace(job, system_prompt=system)
        if edit:
            job = replace(job, system_prompt=ref_edit.extend(job.system_prompt, edit))
        messages, images = self.prompts.build(job, transport, edit_mode=edit_mode)
        files = await _worker(lambda: self.models.ensure(choice, settings, progress))
        started = time.monotonic()

        async def generate(request):
            with capture(unique_id, node_type, model, extra_pnginfo) as attempt:
                answer, thought, stats = await _worker(lambda: self.generate(
                    choice, files, request, images, settings, seed, greedy, keep_model_loaded, progress))
                attempt.update(thought, stats)
                if not answer.strip():
                    attempt.status = "failed"
                return answer, thought, stats

        text, reasoning, usage = await generate(messages)
        runtime = usage.pop("runtime", {})
        if not text.strip():
            raise RuntimeError(f"{self.writer} returned no final prompt. Open Last reasoning to inspect the attempt. "
                               "If thinking used the output budget, increase max_new_tokens or disable thinking "
                               f"in {self.options_name}.")
        reading = read_answer(job, text, bindings=bindings)
        attempts, repaired = 1, False
        retry = repair.instruct(reading.issues)
        if settings.repair_once and retry and not repair.hopeless(reading.issues, reading.sections, guide_prompt.FIELDS_FOR_MODE[task]):
            amended = replace(job, prompt=job.prompt + retry)
            request, _ = self.prompts.build(amended, transport, edit_mode=edit_mode)
            another, thought, another_usage = await generate(request)
            another_usage.pop("runtime", None)
            attempts += 1
            if another.strip():
                candidate = read_answer(job, another, bindings=bindings)
                if repair.better(reading.issues, candidate.issues):
                    reading, reasoning, repaired = candidate, thought, True
            usage = {key: usage[key] + another_usage[key] for key in usage.keys() & another_usage.keys()
                     if isinstance(usage[key], (int, float)) and isinstance(another_usage[key], (int, float))}
        findings = checks.describe(reading.issues)
        if settings.self_check != "none" and reading.issues:
            announce(unique_id, reading.issues, kind="check")
        report = {"model": model, "source": choice.reference, "format": choice.fmt, "task": task,
                  "runtime": runtime,
                  "generations": attempts, "repaired": repaired, "elapsed_seconds": round(time.monotonic() - started, 3),
                  "generation": {"greedy": greedy, "seed": seed, **asdict(settings)}, "usage": usage,
                  "references": [one.to_dict() for one in manifest], "media": transport.metadata(),
                  "videos": list(transport.videos), "notes": list(transport.notes),
                  "findings": [asdict(one) for one in reading.issues]}
        outputs = (reading.text,) + tuple(reading.sections.get(name, "") for name in ALL_FIELDS) + (
            reference_text, reasoning, findings, json.dumps(report, ensure_ascii=False, indent=2))
        memory.keep(unique_id, node_type, outputs, given, references=_snapshots(assets, transport, "native"), fields=ALL_FIELDS)
        progress.finish((findings + "\n\n" if findings else "") + reading.text[-2000:])
        return outputs + (handed,)


class MiniMaxH3QwenRewriter(FullRewriter):
    writer = "Qwen"
    models = qwen_models
    prompts = qwen_prompt
    options_type = OPTIONS_TYPE
    options_name = "Qwen Rewriter Options"
    resolve_options = staticmethod(resolve_options)
    model_tip = "Full LightX2V SFT or its GGUF conversion. FL2VA serves T2VA/I2VA/L2VA/FL2VA; Ref2VA serves Ref2VA."
    system_tip = "Empty uses LightX2V's inference prefix and the official task guide. A nonempty value replaces that entire system prompt."
    DESCRIPTION = (
        "Direct multimodal rewriting with the full LightX2V Qwen3.5 9B / Qwen3.8 27B "
        "SFT checkpoints or their GGUF conversions. No separate captioner or LoRA is required. "
        "Ordered references and instructions reach the writer; original conditioning passes through references. "
        "Video uses timestamped samples. Audio uses explicit descriptions because these checkpoints have no audio encoder."
    )

    @classmethod
    def VALIDATE_INPUTS(cls, model, bypass=False, repeat_last=False):
        return cls._validate_model(model, bypass, repeat_last)

    @staticmethod
    def validate_choice(choice, task, assets):
        qwen_prompt.validate_family(choice.family, task, assets)

    @staticmethod
    def default_system(task, auto_download, progress):
        guide = guides.text(guide_prompt.GUIDE_FOR_MODE[task], auto_download, progress)
        return qwen_prompt.system(guide, task)

    @staticmethod
    def generate(*args):
        return qwen_engine.generate(*args)


NODE_CLASS_MAPPINGS = {"MiniMaxH3QwenRewriter": MiniMaxH3QwenRewriter, "MiniMaxH3QwenRewriterOptions": MiniMaxH3QwenRewriterOptions}
NODE_DISPLAY_NAME_MAPPINGS = {NODE: "MiniMax-H3 Qwen Rewriter", "MiniMaxH3QwenRewriterOptions": "MiniMax-H3 Qwen Rewriter Options"}
