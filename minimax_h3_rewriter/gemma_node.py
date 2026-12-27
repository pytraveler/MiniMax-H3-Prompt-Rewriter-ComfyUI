"""One Gemma 4 checkpoint for all five MiniMax-H3 prompt tasks."""

from __future__ import annotations

from dataclasses import dataclass

from . import catalog, gemma_models, gemma_native, gemma_prompt, qwen_engine, qwen_prompt
from .qwen_node import FullRewriter
from .qwen_options import FullOptions, FullRewriterOptions

OPTIONS_TYPE = "H3_GEMMA_PROMPT_EXTEND_OPTIONS"


@dataclass(frozen=True)
class GemmaOptions(FullOptions):
    max_new_tokens: int = 8192
    context_size: int = 16384
    temperature: float = 1.0
    top_p: float = 0.95
    top_k: int = 64
    min_p: float = 0.0

    def __post_init__(self):
        super().__post_init__()
        if type(self.min_p) not in (int, float) or not 0 <= self.min_p <= 1:
            raise ValueError("min_p must be between 0 and 1.")


class MiniMaxH3GemmaPromptExtendOptions(FullRewriterOptions):
    settings_type = GemmaOptions
    RETURN_TYPES = (OPTIONS_TYPE,)
    DESCRIPTION = "Sampling, context, SFT, GGUF, media and system prompt settings for Gemma Prompt Extend."

    @classmethod
    def INPUT_TYPES(cls):
        inputs = super().INPUT_TYPES()
        specs = inputs["required"]
        specs["max_new_tokens"][1]["tooltip"] = "Includes thinking. Leave enough context for instructions and images."
        specs["thinking"][1]["tooltip"] = "Use Gemma's thinking template. The reasoning output is separate."
        specs["auto_download"][1]["tooltip"] = "Fetch the selected SFT or GGUF files and Wuli-art instructions. GGUF also needs llama.cpp."
        inputs["optional"]["system_prompt_file"][1]["tooltip"] = (
            "Default guide uses Wuli-art's instructions for the chosen task. The node's system_prompt takes priority."
        )
        return inputs


class MiniMaxH3GemmaPromptExtend(FullRewriter):
    writer = "Gemma"
    models = gemma_models
    prompts = gemma_prompt
    options_type = OPTIONS_TYPE
    options_name = "Gemma Prompt Extend Options"
    model_tip = "Wuli-art Gemma 4 E4B or 12B. SFT loads one safetensors file in ComfyUI. GGUF needs its matching mmproj."
    system_tip = "Empty uses Wuli-art's instructions for the selected task. Text here replaces them."
    DESCRIPTION = (
        "Expand a short prompt for MiniMax-H3 with Gemma 4 Prompt Extend. The same model handles "
        "text, exact first/last frames and ordered references. Video uses sampled frames. "
        "Supply sound descriptions through + instr. The references output keeps the original media."
    )

    @classmethod
    def VALIDATE_INPUTS(cls, model, bypass=False, repeat_last=False):
        return cls._validate_model(model, bypass, repeat_last)

    @staticmethod
    def resolve_options(value):
        if value is None:
            return GemmaOptions()
        if not isinstance(value, GemmaOptions):
            raise ValueError("Connect MiniMax-H3 Gemma Prompt Extend Options to options.")
        return value

    @staticmethod
    def validate_choice(choice, task, assets):
        qwen_prompt.validate_references(task, assets)

    @staticmethod
    def default_system(task, auto_download, progress):
        return gemma_prompt.system(task, auto_download, progress)

    @staticmethod
    def generate(choice, files, messages, images, settings, seed, greedy, keep_loaded, progress):
        args = (*files, messages, images, settings, seed, greedy, keep_loaded, progress)
        if choice.fmt == catalog.FORMAT_SAFETENSORS:
            text, reasoning, usage = gemma_native.generate(*args)
        else:
            gemma_native.unload()
            text, reasoning, usage = qwen_engine.generate_gguf(
                *args, label="Gemma", server_args=("--jinja", "--parallel", "1"))
        if usage.get("finish_reason") != "stop":
            raise RuntimeError("Gemma did not finish the prompt. Open Last reasoning. Increase max_new_tokens "
                               "and context_size or disable thinking in Gemma Prompt Extend Options.")
        restored = gemma_prompt.restore_headings(text)
        if restored != text:
            usage["restored_headings"] = True
        return restored, reasoning, usage


NODE_CLASS_MAPPINGS = {
    "MiniMaxH3GemmaPromptExtend": MiniMaxH3GemmaPromptExtend,
    "MiniMaxH3GemmaPromptExtendOptions": MiniMaxH3GemmaPromptExtendOptions,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    gemma_models.NODE: "MiniMax-H3 Gemma Prompt Extend",
    "MiniMaxH3GemmaPromptExtendOptions": "MiniMax-H3 Gemma Prompt Extend Options",
}
