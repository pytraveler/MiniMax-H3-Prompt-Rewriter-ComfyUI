"""Gemma Prompt Extend stays compatible with the full rewriter reference contract."""

import asyncio
import hashlib
import json

import numpy as np
import pytest

from minimax_h3_rewriter import (
    catalog, checks, gemma_models, gemma_native, gemma_node, gemma_prompt, model_sections, paths, routes,
    qwen_engine, qwen_node, qwen_prompt, ref_edit, system_prompts,
)
from minimax_h3_rewriter.api_contract import ContractError, make_job
from minimax_h3_rewriter.api_multimedia import arrange_references
from minimax_h3_rewriter.gemma_node import GemmaOptions, MiniMaxH3GemmaPromptExtend as Writer
from minimax_h3_rewriter.qwen_options import QwenOptions


def test_catalogue_merges_ten_quants_and_six_originals_and_keeps_user_entries():
    original = {"writers": [{"name": "Mine"}]}
    merged, _ = catalog.merge(original, catalog._seed())
    assert merged["writers"][0]["name"] == "Mine"
    assert model_sections.sections_of(gemma_models.NODE) == ("gemma_extend",)
    entries = catalog._entries(merged, "gemma_extend")
    assert len(entries) == 16
    assert entries[0].is_gguf and "Q5_K_M" in entries[0].file
    originals = [entry for entry in entries if entry.fmt == "safetensors"]
    assert {one.file for one in originals} == {
        f"gemma4_{size}_h3_pe_{precision}.safetensors"
        for size in ("12b", "e4b") for precision in ("bf16", "fp8_scaled", "int8")}
    assert all(one.repo == gemma_prompt.REPO and not one.mmproj and "SFT" in one.label for one in originals)
    existing = {"gemma_extend": [one for one in merged["gemma_extend"] if one["format"] == "gguf"]}
    updated, _ = catalog.merge(existing, catalog._seed())
    assert updated["gemma_extend"] == merged["gemma_extend"]
    for size, precision in (("E4B", "F16"), ("12B", "F32")):
        stem = f"MiniMax-H3-Prompt-Extend-Gemma4-{size}"
        group = [one for one in entries if one.repo == f"pytraveler/{stem}-GGUF"]
        assert {one.file for one in group} == {
            f"{stem}-{quant}.gguf" for quant in ("Q3_K_M", "Q4_K_M", "Q5_K_M", "Q6_K", "Q8_0")}
        assert {one.mmproj for one in group} == {f"mmproj-{stem}-{precision}.gguf"}


def test_only_h3_pairs_are_auto_listed_and_a_renamed_copy_resolves(monkeypatch):
    models = gemma_models
    monkeypatch.setattr(catalog, "_data", lambda: {})
    monkeypatch.setattr(catalog, "problem", lambda: "")
    monkeypatch.setattr(models.discovery, "scan_captioner_gguf", lambda arch: [
        ("one", "renamed.gguf", "e4b.gguf"), ("two", "generic.gguf", "e4b.gguf"),
        ("three", "H3-PE.gguf", "12b.gguf")])
    model = dict(arch="gemma4", kind="model", blocks=42, width=2560, names=())
    monkeypatch.setattr(models.discovery, "gguf_header", lambda path:
        dict(model, names=("MiniMax-H3-Prompt-Extend-Gemma4-E4B",)) if path == "renamed.gguf" else
        {"vision": True} if path in ("e4b.gguf", "12b.gguf") else model)
    monkeypatch.setattr(models.gguf_meta, "keys", lambda path, keys: {
        "clip.vision.projector_type": "gemma4v", "clip.vision.projection_dim": 2560 if path == "e4b.gguf" else 3840})
    assert models.model_choices() == ["on disk: one"]
    assert models.resolve("on disk: one").reference == "renamed.gguf"
    assert "E4B" in models.projector_problem("renamed.gguf", "12b.gguf")
    with pytest.raises(ValueError):
        models.resolve("on disk: two")


def test_options_and_sockets():
    assert Writer.RETURN_NAMES == qwen_node.MiniMaxH3QwenRewriter.RETURN_NAMES
    assert Writer.RETURN_TYPES == qwen_node.MiniMaxH3QwenRewriter.RETURN_TYPES
    schema = gemma_node.MiniMaxH3GemmaPromptExtendOptions.INPUT_TYPES()
    assert not {"quantization", "attn_implementation"} & schema["required"].keys()
    assert "system_prompt_file" in schema["optional"]
    settings = Writer.resolve_options(None)
    assert (settings.temperature, settings.top_p, settings.top_k, settings.min_p) == (1, .95, 64, 0)
    assert settings.thinking and settings.max_new_tokens == 8192
    with pytest.raises(ValueError):
        Writer.resolve_options(QwenOptions())
    with pytest.raises(ValueError):
        GemmaOptions(min_p=float("nan"))


@pytest.mark.parametrize("task,code,count,terms", [
    ("T2VA", "T2AV", 0, ()),
    ("I2VA", "I2AV", 1, ("exact first frame at 0.00",)),
    ("L2VA", "L2AV", 1, ("exact final frame at 5.17",)),
    ("FL2VA", "FL2AV", 2, ("exact first frame at 0.00", "exact final frame at 5.17")),
    ("Ref2VA", "REF2AV", 2, ("<Picture 1>: supplied as image 1", "<Picture 2>: supplied as image 2")),
])
def test_same_model_for_all_tasks(task, code, count, terms):
    refs = arrange_references({f"ref_{i}": np.zeros((1, 64, 64, 3)) for i in range(count)},
                              '{"order":["ref_1","ref_0"]}', '{"ref_0":{"text":"Keep the tree."}}')
    job = make_job(profile_id="gemma", task=task, prompt="A bird.", system_prompt="Test guide.", validation="h3",
                   duration=5.17, aspect_ratio="3:2", references=tuple(one.spec for one in refs))
    transport = asyncio.run(qwen_prompt.prepare(refs, GemmaOptions(), 5.17))
    messages, images = gemma_prompt.build(job, transport)
    assert messages[0] == {"role": "system", "content": "Test guide."}
    assert [image.slot for image in images] == [f"ref_{i}" for i in reversed(range(count))]
    parts = qwen_engine.server_messages(messages, images)[1]["content"]
    if count:
        assert [part["type"] for part in parts] == ["image_url"] * count + ["text"]
        text = parts[-1]["text"]
        assert "Keep the tree." in text
    else:
        text = parts
        assert "references:" not in text
    assert all(term in text for term in terms)
    assert f"task: {code}\nresolution: 768P\naspect_ratio: 3:2\neffective_duration: 5.17s\nraw_prompt: A bird." in text


def test_video_and_audio_reference_order():
    refs = arrange_references({"ref_0": np.zeros((4, 64, 64, 3)), "ref_1": {"waveform": None}},
                              '{"roles":{"ref_0":"Video"}}', raw_descriptions='{"ref_1":"Thunder."}')
    job = make_job(profile_id="gemma", task="Ref2VA", prompt="Storm.", system_prompt="Test.", validation="h3",
                   references=tuple(one.spec for one in refs))
    transport = asyncio.run(qwen_prompt.prepare(refs, GemmaOptions(video_max_frames=2, batch_video_fps=1), 5))
    messages, images = gemma_prompt.build(job, transport)
    block = messages[1]["content"][-1]["text"]
    assert "<Audio 1>" in block and "Thunder." in block
    assert len(images) == 2 and block.count("<Video 1>") == 1
    assert "image 1 at 0.00s" in block and "image 2 at" in block
    assert "<Video 2>" not in block


def test_bypass_and_missing_audio_do_not_fetch_files(monkeypatch):
    monkeypatch.setattr(gemma_models, "resolve", lambda _: gemma_models.Choice("x", "y", "z"))
    monkeypatch.setattr(gemma_models, "ensure", lambda *_: pytest.fail("fetched model"))
    monkeypatch.setattr(gemma_prompt, "system", lambda *_: pytest.fail("fetched instructions"))
    args = dict(reference_layout="{}", task="Ref2VA", resolution="16:9", duration=5.,
                model="Gemma", prompt="Voice.", ref_0={"waveform": None})
    assert asyncio.run(Writer().execute(**args, bypass=True))[0] == "Voice."
    with pytest.raises(ContractError, match=r"Gemma cannot hear[\s\S]*\+ instr"):
        asyncio.run(Writer().execute(**args))


def test_custom_guide_and_repeat_use_gemma_identity(tmp_path, monkeypatch):
    monkeypatch.setattr(system_prompts, "root", lambda: tmp_path)
    system_prompts.save("mine.md", "Use a quiet scene.")
    monkeypatch.setattr(gemma_prompt, "system", lambda *_: pytest.fail("fetched instructions"))
    monkeypatch.setattr(gemma_models, "resolve", lambda _: gemma_models.Choice("x", "y", "z"))
    monkeypatch.setattr(gemma_models, "ensure", lambda *_: ("model", "projector"))
    monkeypatch.setattr(qwen_node.memory, "LAST", {})
    monkeypatch.setattr(qwen_node.resident, "settle", lambda *_: None)
    systems = []

    def generate(model, projector, messages, *args, **kwargs):
        systems.append(messages[0]["content"])
        assert kwargs["label"] == "Gemma"
        assert kwargs["server_args"] == ("--jinja", "--parallel", "1")
        return ("integrated_multimodal_description: [Shot 1] A boat.\n"
                "overall_soundscape: Waves.\nnon_diegetic_music: N/A", "", {"finish_reason": "stop"})

    monkeypatch.setattr(qwen_engine, "generate_gguf", generate)
    args = dict(reference_layout="{}", task="T2VA", resolution="16:9", duration=5.,
                model="Gemma", prompt="Boat.", unique_id="gemma-test",
                options=GemmaOptions(system_prompt_file="mine.md", auto_download=False))
    result = asyncio.run(Writer().execute(**args))
    assert qwen_node.memory.recall("gemma-test").node_class == gemma_models.NODE
    repeated = asyncio.run(Writer().execute(**args, repeat_last=True))
    assert repeated[0] == result[0] and json.loads(repeated[-2])["generations"] == 0
    asyncio.run(Writer().execute(**args, system_prompt="Inline."))
    assert systems == ["Use a quiet scene.", "Inline."]


def test_verified_workflow_cache_and_system_editor(tmp_path, monkeypatch):
    monkeypatch.setattr(gemma_prompt.guides, "root", lambda: str(tmp_path))
    raw = json.dumps({"nodes": [{"type": "StringFormat", "widgets_values": [
        "<|turn>system\n<|think|>\nFor testing.<turn|>\n<|turn>user\n{d}"]}]}).encode()
    monkeypatch.setitem(gemma_prompt.SHA256, "fl2va", hashlib.sha256(raw).hexdigest())
    with pytest.raises(RuntimeError, match="auto_download"):
        gemma_prompt.system("I2VA", False)
    path = tmp_path / "minimax_h3_gemma4_pe_fl2va.json"
    path.write_bytes(raw)
    assert system_prompts.template("FL2VA", False, False, gemma=True) == "For testing."
    path.write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="Unexpected Gemma"):
        gemma_prompt.system("L2VA", False)
    with pytest.raises(RuntimeError, match="ref2va"):
        gemma_prompt.system("Ref2VA", False)


def test_gemma_layout_repairs_do_not_invent_content():
    alignment = ("How the reference pictures align with the target video - Picture 1 (from Shot 1) aligns with "
                 "the start. Picture 2 (from Shot 1) aligns with the end.")
    body = "[Shot 1] A circle.\n\noverall_soundscape\nA bell.\n\nnon_diegetic_music\nN/A"
    result = gemma_prompt.restore_headings(alignment + "\n\n" + body)
    assert "integrated_multimodal_description: [Shot 1]" in result
    assert "overall_soundscape:\nA bell." in result and "non_diegetic_music:\nN/A" in result
    assert not checks._tags(result, "fl2va", ["image", "image"])
    assert checks._tags("Picture 1 and Picture 2.", "fl2va", ["image", "image"])
    assert gemma_prompt.restore_headings("A short answer.") == "A short answer."
    assert gemma_prompt.restore_headings(result) == result


def test_no_partial_output_after_budget_exhaustion(monkeypatch):
    monkeypatch.setattr(qwen_engine, "generate_gguf", lambda *a, **k: ("Half", "", {"finish_reason": "length"}))
    with pytest.raises(RuntimeError, match="max_new_tokens"):
        Writer.generate(gemma_models.Choice("x", "y", "z"), ("model", "projector"), [], [], GemmaOptions(), 1, False, False, None)


def test_gemma_keeps_picture_numbers_independent_of_preceding_video():
    frame = np.zeros((1, 64, 64, 3))
    refs = arrange_references({"ref_0": frame.repeat(4, axis=0), "ref_1": frame, "ref_2": frame},
                              '{"roles":{"ref_0":"Video"}}')
    job = make_job(profile_id="gemma", task="Ref2VA", prompt="Scene.", system_prompt="Test.", validation="h3",
                   references=tuple(one.spec for one in refs))
    transport = asyncio.run(qwen_prompt.prepare(refs, GemmaOptions(video_max_frames=2, batch_video_fps=1), 5))
    messages, images = gemma_prompt.build(job, transport)
    assert [i.slot for i in images] == ["ref_1", "ref_2", "ref_0", "ref_0"]
    block = messages[1]["content"][-1]["text"]
    assert block.index("<Video 1>") < block.index("<Picture 1>") < block.index("<Picture 2>")
    assert "image 3 at 0.00s" in block and "image 4 at" in block
    assert "<Picture 1>: supplied as image 1" in block and "<Picture 2>: supplied as image 2" in block


@pytest.mark.parametrize("backend", [gemma_prompt, qwen_prompt])
def test_clothing_source_is_attached_to_the_correct_images_only(backend):
    frame = np.zeros((1, 64, 64, 3))
    refs = arrange_references({"ref_0": frame.repeat(4, axis=0), "ref_1": frame},
                              '{"roles":{"ref_0":"Video"}}')
    job = make_job(profile_id="local", task="Ref2VA", prompt="Swap.", system_prompt="Test.", validation="h3",
                   references=tuple(one.spec for one in refs))
    transport = asyncio.run(qwen_prompt.prepare(refs, GemmaOptions(video_max_frames=2, batch_video_fps=1), 5))
    normal, baseline = backend.build(job, transport)
    assert "Clothing source." not in str(normal)
    pictured, picture_order = backend.build(job, transport, edit_mode=ref_edit.REPLACE)
    assert picture_order == baseline
    assert "Replacement character and clothing." in str(pictured)
    assert "Source scene and performance." in str(pictured)
    assert "Ignore this outfit" not in str(pictured)
    messages, images = backend.build(job, transport, edit_mode=ref_edit.KEEP_CLOTHING)
    assert images == baseline
    labels = {}
    seen = 0
    prefix = ""
    for part in messages[1]["content"]:
        if part["type"] == "text":
            prefix += part["text"]
        else:
            labels.setdefault(images[seen].slot, prefix)
            seen += 1
            prefix = ""
    assert seen == 3
    assert "Clothing source." in labels["ref_0"] and "Ignore this outfit" not in labels["ref_0"]
    assert "Ignore this outfit" in labels["ref_1"] and "Clothing source." not in labels["ref_1"]


def _native_file(path, width=2560, blocks=42):
    header = json.dumps({
        "model.embed_tokens.weight": {"shape": [262144, width]},
        "model.layers.0.post_feedforward_layernorm.weight": {},
        f"model.layers.{blocks - 1}.self_attn.q_norm.weight": {},
        "vision_tower.encoder.layers.0.input_layernorm.weight": {},
    }).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(len(header).to_bytes(8, "little") + header)


def test_native_discovery_status_and_offline_run(tmp_path, monkeypatch):
    folder = tmp_path / "text_encoders"
    file = "gemma4_e4b_h3_pe_bf16.safetensors"
    path = folder / "wuli" / "h3" / file
    _native_file(path)
    monkeypatch.setattr(paths, "llm_roots", lambda: [str(tmp_path / "LLM")])
    monkeypatch.setattr(paths, "models_root", lambda: str(tmp_path / "LLM"))
    monkeypatch.setattr(gemma_models.discovery, "_comfy_roots", lambda names: [str(folder)] if "text_encoders" in names else [])
    monkeypatch.setattr(gemma_models.discovery, "scan_captioner_gguf", lambda **kw: [])
    monkeypatch.setattr(catalog, "_data", catalog._seed)
    monkeypatch.setattr(catalog, "problem", lambda: "")
    monkeypatch.setattr(catalog, "search_nested_folders", lambda: False)
    assert not gemma_models.native_path(gemma_prompt.REPO, file)
    monkeypatch.setattr(catalog, "search_nested_folders", lambda: True)
    monkeypatch.setattr(gemma_native, "check_support", lambda size: None)
    label = next(label for label in gemma_models.model_choices() if "E4B" in label and "SFT BF16" in label)
    assert len(gemma_models.model_choices()) == 16
    assert model_sections.model_options("gemma_extend")["details"][label]["status"] == "on_disk"
    choice = gemma_models.resolve(label)
    assert gemma_models.ensure(choice, GemmaOptions(auto_download=False), None) == (str(path), "E4B")
    assert gemma_models.resolve("on disk: " + file) == choice


def test_native_form_offers_one_file_and_checks_shape(tmp_path):
    path = tmp_path / "gemma.safetensors"
    _native_file(path, 3840, 48)
    raw = {"name": "Gemma", "format": "safetensors", "repo": str(tmp_path)}
    offered = routes._check_entry("gemma_extend", raw)
    assert [entry["file"] for entry in offered["files"]] == [path.name]
    assert not offered["projectors"]
    raw["file"] = path.name
    assert routes._check_entry("gemma_extend", raw)["verdict"] == "good"
    path.write_bytes(b"bad")
    assert routes._check_entry("gemma_extend", raw)["verdict"] == "bad"
    with pytest.raises(catalog.CatalogWriteError):
        model_sections.clean_entry("gemma_extend", dict(raw, mmproj="mmproj.gguf"))
    with pytest.raises(catalog.CatalogWriteError):
        model_sections.clean_entry("qwen_rewriters", raw)


def test_native_fetches_only_one_file_and_checks_support_first(monkeypatch, tmp_path):
    from minimax_h3_rewriter import nodes
    name = "gemma4_12b_h3_pe_fp8_scaled.safetensors"
    path = tmp_path / name
    downloads = []
    def fetch(repo, root, allow, *args):
        downloads.append((repo, allow))
        _native_file(path, 3840, 48)
    monkeypatch.setattr(nodes, "_fetch", fetch)
    monkeypatch.setattr(nodes, "models_root", lambda: str(tmp_path))
    monkeypatch.setattr(paths, "llm_roots", lambda: [str(tmp_path)])
    monkeypatch.setattr(gemma_models, "_native_files", lambda: [])
    choice = gemma_models.Choice(gemma_prompt.REPO, name, "", fmt="safetensors")
    def unsupported(size):
        assert size == "12B"
        raise RuntimeError("update ComfyUI")
    monkeypatch.setattr(gemma_native, "check_support", unsupported)
    with pytest.raises(RuntimeError, match="update ComfyUI"):
        gemma_models.ensure(choice, GemmaOptions(), None)
    monkeypatch.setattr(gemma_native, "check_support", lambda size: None)
    with pytest.raises(RuntimeError, match="auto_download"):
        gemma_models.ensure(choice, GemmaOptions(auto_download=False), None)
    assert not downloads
    assert gemma_models.ensure(choice, GemmaOptions(), None) == (str(path), "12B")
    assert downloads == [(gemma_prompt.REPO, (name,))]


def test_e4b_tower_weights_and_quantization_keys_reach_comfyui():
    weight, scale, audio, text = object(), object(), object(), object()
    original = {"vision_tower.layer.weight": weight, "vision_tower.layer.weight_scale": scale,
                "audio_tower.layer.weight": audio, "model.layers.0.weight": text}
    converted = gemma_native._e4b_keys(original)
    assert converted == {"vision_model.layer.weight": weight, "vision_model.layer.weight_scale": scale,
                         "audio_model.layer.weight": audio, "model.layers.0.weight": text}
    assert gemma_native._e4b_keys(converted) == converted


def test_native_template_and_image_budget():
    messages = [{"content": "Guide"}, {"content": [{"type": "image"}, {"type": "text", "text": "Hint"},
                                                    {"type": "image"}, {"type": "text", "text": "Request"}]}]
    template = gemma_native._template(messages, "E4B", True)
    assert "<|think|>" in template
    assert template.index("<|image|>") < template.index("Hint") < template.rindex("<|image|>") < template.index("Request")
    assert gemma_native._template(messages, "12B", False).endswith("<channel|>")
    assert "<channel|>" not in gemma_native._template(messages, "E4B", False)
    tokens = {"gemma4": [[(1, 1), ({"type": "image", "max_soft_tokens": 280}, 1)]]}
    assert gemma_native._budget(tokens, [1], GemmaOptions()) == 281
    with pytest.raises(RuntimeError, match="encode"):
        gemma_native._budget(tokens, [1, 2], GemmaOptions())
    with pytest.raises(ValueError, match="context_size"):
        gemma_native._budget(tokens, [1], GemmaOptions(max_new_tokens=900, context_size=1024))
