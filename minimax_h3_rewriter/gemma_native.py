"""Single-file Gemma 4 Prompt Extend through ComfyUI's text encoder runtime."""

from __future__ import annotations

import io
import os
import threading

from . import devices, engine, qwen_engine, resident
from .constants import normalize_seed
from .qwen_prompt import split_reasoning
from .reasoning import current as current_attempt

_LOCK = threading.RLock()
_CLIP = None
_KEY = None


def check_support(size):
    try:
        import comfy.sd as sd
        from comfy.text_encoders import gemma4
    except ImportError:
        sd = gemma4 = None
    if not (hasattr(gemma4, "Gemma4_" + size) and hasattr(getattr(sd, "CLIP", None), "generate")):
        raise RuntimeError(f"Gemma SFT needs ComfyUI with Gemma 4 {size} text generation. "
                           "Update ComfyUI or select a Prompt Extend GGUF.")


def holding():
    return _KEY[0] if _KEY else ""


def unload():
    global _CLIP, _KEY
    with _LOCK:
        clip, _CLIP, _KEY = _CLIP, None, None
        if clip is not None:
            import comfy.model_management as mm
            if hasattr(mm, "unload_model_and_clones"):
                mm.unload_model_and_clones(clip.patcher)


def _e4b_keys(state):
    prefixes = {"vision_tower": "vision_model", "audio_tower": "audio_model"}
    result = {}
    for key, tensor in state.items():
        prefix, dot, name = key.partition(".")
        result[prefixes.get(prefix, prefix) + dot + name] = tensor
    return result


def _e4b_clip(path, options):
    # Wuli-art uses HF tower names in E4B. Rename the references (including
    # quantization scales) before ComfyUI builds the encoder, without copying weights.
    import comfy.sd
    import comfy.utils

    state, metadata = comfy.utils.load_torch_file(path, safe_load=True, return_metadata=True)
    state, _ = comfy.utils.convert_old_quants(state, metadata=metadata)
    return comfy.sd.load_text_encoder_state_dicts(state_dicts=[_e4b_keys(state)], model_options=options)


def _load(path, size, device, progress):
    global _CLIP, _KEY
    import comfy.sd
    import torch

    device = devices.validate(device)
    key = (path, device, os.stat(path).st_mtime_ns)
    if _KEY != key:
        unload()
        progress.text("Loading Gemma 4 SFT in ComfyUI", force=True)
        options = {} if device == "auto" else {"load_device": torch.device(device)}
        if device == "cpu":
            options["offload_device"] = torch.device("cpu")
        if size == "E4B":
            _CLIP = _e4b_clip(path, options)
        else:
            _CLIP = comfy.sd.load_clip(ckpt_paths=[path], model_options=options)
        _KEY = key
    return _CLIP


def _template(messages, size, thinking):
    # The stock template appends all pictures after the text. Keep each
    # instruction beside its own image, including mixed video/picture prompts.
    content = messages[1]["content"]
    if isinstance(content, list):
        content = "".join("\n\n<|image><|image|><image|>\n\n" if part["type"] == "image"
                          else part["text"] for part in content)
    think = "<|think|>\n" if thinking else ""
    prime = "<|channel>thought\n<channel|>" if size == "12B" and not thinking else ""
    return (f'<|turn>system\n{think}{messages[0]["content"]}<turn|>\n'
            f"<|turn>user\n{content}<turn|>\n<|turn>model\n{prime}")


def _picture(frame):
    import numpy as np
    import torch
    from PIL import Image

    with Image.open(io.BytesIO(frame.jpeg)) as image:
        rgb = np.array(image.convert("RGB"), dtype=np.float32)
    return torch.from_numpy(rgb).unsqueeze(0).div_(255.0)


def _budget(tokens, images, settings):
    # ComfyUI replaces each marker with one embedding containing up to
    # max_soft_tokens visual tokens. Count those before it allocates the KV cache.
    rows = next(iter(tokens.values()))
    embeddings = [item[0] for row in rows for item in row
                  if isinstance(item[0], dict) and item[0].get("type") == "image"]
    if len(embeddings) != len(images):
        raise RuntimeError("ComfyUI could not encode all Gemma images. Update ComfyUI or select a GGUF.")
    budget = sum(map(len, rows)) + sum(item.get("max_soft_tokens", 280) - 1 for item in embeddings)
    if budget + settings.max_new_tokens > settings.context_size:
        raise ValueError(f"Gemma input needs up to {budget} tokens. With {settings.max_new_tokens} output tokens "
                         f"this exceeds context_size={settings.context_size}. Reduce frames or increase context_size.")
    return budget


def generate(path, size, messages, images, settings, seed, greedy, keep_loaded, progress):
    import torch

    with resident.in_use(), _LOCK, torch.inference_mode():
        qwen_engine.unload()
        engine.unload()
        try:
            clip = _load(path, size, settings.device, progress)
            tokens = clip.tokenize(_template(messages, size, settings.thinking),
                                   images=[_picture(frame) for frame in images], skip_template=True, min_length=1)
            budget = _budget(tokens, images, settings)
            progress.text("Writing the Gemma prompt", force=True)
            generated = clip.generate(
                tokens, do_sample=not greedy and settings.temperature > 0, max_length=settings.max_new_tokens,
                temperature=settings.temperature, top_k=settings.top_k, top_p=settings.top_p, min_p=settings.min_p,
                repetition_penalty=settings.repetition_penalty, seed=normalize_seed(seed))
            text, thought = split_reasoning(clip.decode(generated).strip())
            limited = len(generated) >= settings.max_new_tokens and generated[-1] not in (1, 50, 106)
            usage = {"prompt_token_budget": budget, "completion_tokens": len(generated),
                     "finish_reason": "length" if limited else "stop",
                     "runtime": {"backend": "comfyui", "family": size, "device": str(clip.patcher.load_device)}}
            attempt = current_attempt()
            if attempt is not None:
                attempt.update(thought, usage)
            return text, thought, usage
        except BaseException:
            keep_loaded = False
            raise
        finally:
            if not keep_loaded:
                unload()
