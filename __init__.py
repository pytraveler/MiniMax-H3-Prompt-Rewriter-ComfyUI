"""ComfyUI prompt writers, rewriters and reference tools for MiniMax-H3 and P-H3."""

import importlib
import logging

from .minimax_h3_rewriter import routes as _routes  # registers HTTP routes
from .minimax_h3_rewriter import resident as _resident
from .minimax_h3_rewriter.nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
from .minimax_h3_rewriter import writer_8b

NODE_CLASS_MAPPINGS.update(writer_8b.NODE_CLASS_MAPPINGS)
NODE_DISPLAY_NAME_MAPPINGS.update(writer_8b.NODE_DISPLAY_NAME_MAPPINGS)

log = logging.getLogger(__name__)

try:
    _resident.install()
except Exception:  # noqa: BLE001 - the nodes must still load
    log.warning("[minimax_h3_rewriter] unloading not hooked into ComfyUI's own", exc_info=True)

for _module_name, _label in (
    ("multi_caption", "Multi Reference Caption"),
    ("universal", "Universal Writer"),
    ("multiclip_node", "MultiClip Writer"),
    ("api_writer", "API Universal Writer"),
    ("qwen_node", "Qwen Rewriter"),
    ("gemma_node", "Gemma Prompt Extend"),
    ("prompt_check", "Prompt Check"),
    ("preset_node", "Prompt Presets"),
    ("reference_adapter", "Reference Adapter"),
    ("reference_slots", "Reference Slots"),
    ("refmod_node", "RefMod"),
    ("refmod_stack_node", "RefMod Stack"),
    ("reference_encode", "Reference Encode"),
    ("ph3_node", "P-H3 Prompt Writer"),
    ("image_writer", "MiniMax-H3 Image Prompt Writer"),
    ("writer_omni", "Prompt Rewriter Omni"),
    ("universal_rewriter", "Universal Rewriter"),
    ("reduce_node", "Prompt Reducer"),
    ("embedding_node", "Effect Embeddings"),
    ("trigger_node", "LoRA Triggers"),
):
    try:
        _module = importlib.import_module(f".minimax_h3_rewriter.{_module_name}", __name__)
    except Exception:
        log.warning(
            "[minimax_h3_rewriter] '%s' needs a newer ComfyUI than this one, so it is not "
            "registered. Every other node in the pack is unaffected.",
            _label,
            exc_info=True,
        )
        continue
    NODE_CLASS_MAPPINGS.update(_module.NODE_CLASS_MAPPINGS)
    NODE_DISPLAY_NAME_MAPPINGS.update(_module.NODE_DISPLAY_NAME_MAPPINGS)

WEB_DIRECTORY = "./web/js"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
