"""Run one outline or clip through the pack's local engines or API contract."""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace

from . import api_config, api_multimedia, api_text, checks, guide_prompt, nodes, qwen_engine, qwen_prompt
from .api_client import ApiClient, validate_job
from .api_contract import ContractError, Generation, make_job
from .api_models import effective_profile
from .api_secrets import SecretResolver
from .api_writer import _announce_previews, _cancelled, _snapshots
from .discovery import check_encoders
from .image_gguf import SELECT_MODEL
from .qwen_options import QwenOptions

LOCAL = "Local GGUF"
API = "API Writer"


class Session:
    def __init__(self, backend, profile_id, model, options, local, writer, vision, seed, keep,
                 resolution, task, mode, side, frames, audio_seconds, progress, node_id):
        self.api = backend == API
        self.options, self.local = options, local
        self.task, self.mode, self.resolution = task, mode, resolution
        self.writer, self.vision = writer, vision
        self.side, self.frames, self.audio_seconds = side, frames, audio_seconds
        self.seed, self.keep = seed, keep
        self.progress, self.node_id = progress, node_id
        self.requests = 0
        self.notes = []
        self.previews = None
        self.files = None
        self.context = max(16384, local["n_ctx"])
        self.profile_id, self.model = "local", ""
        if self.api:
            self.profiles = api_config.load_profiles()
            self.profile = effective_profile(self.profiles.resolve(profile_id), model)
            self.profile_id, self.model = profile_id, self.profile.model
            self.generation = Generation(options.max_tokens, None if options.temperature == -1 else options.temperature,
                                         None if seed == -1 else seed)
        else:
            self.generation = Generation(local["max_new_tokens"])

    def job(self, prompt, instruction, duration, assets, planning):
        return make_job(profile_id=self.profile_id, model=self.model, prompt=prompt,
                        system_prompt=instruction, task=self.task, duration=duration,
                        aspect_ratio=self.resolution, generation=self.generation, media_mode=self.mode,
                        references=tuple(a.spec for a in assets), validation="custom" if planning else "h3",
                        response_format=self.options.response_format if self.api and not planning else "text")

    async def ask(self, assets, prompt, instruction, duration, *, planning=False, last=False, bindings=()):
        api_multimedia._checkpoint(_cancelled)
        job = self.job(prompt, instruction, duration, assets, planning)
        opts = self.options
        if self.api:
            validate_job(job, self.profile)
            if planning:
                validate_job(replace(job, validation="h3", response_format=opts.response_format), self.profile)
            assets, copies = await api_multimedia.prepare_references_async(
                assets, media_mode=self.mode, max_side=self.side, byte_limit=self.profile.limits.request_bytes,
                video_max_frames=self.frames, video_sample_seconds=opts.video_sample_seconds,
                video_max_seconds=opts.video_max_seconds, target_seconds=duration, batch_video_fps=opts.batch_video_fps,
                audio_max_seconds=self.audio_seconds, audio_sample_rate=opts.audio_sample_rate, cancelled=_cancelled)
            job = replace(job, references=tuple(a.spec for a in assets))
        elif self.mode == "descriptions":
            if any(not entry.description.strip() for entry in job.manifest):
                raise ContractError("Fill each enabled reference and sound description via + instr.")
            copies = api_multimedia.Transport((), (), (), ())
        else:
            settings = QwenOptions(image_max_side=self.side, video_max_frames=self.frames,
                                   batch_video_fps=opts.batch_video_fps, video_sample_seconds=opts.video_sample_seconds,
                                   video_max_seconds=opts.video_max_seconds)
            copies = await qwen_prompt.prepare(assets, settings, duration, _cancelled)
        if self.previews is None:
            if copies.images:
                _announce_previews(self.node_id, assets, copies)
            self.previews = _snapshots(assets, copies, self.mode)
        self.notes.extend(copies.notes)
        if self.api:
            client = ApiClient(self.profiles, authorize=SecretResolver(), deadline=opts.timeout_seconds,
                               timeout=(5., opts.timeout_seconds), images=copies.images, audios=copies.audios)
            result = await api_text.write_async(job, client, repair_once=opts.repair_once and not planning,
                                                cancelled=_cancelled, bindings=bindings)
            info = json.loads(result.report)
            self.requests += info["requests"]
            self.notes.extend(info["notes"])
            reading = result.reading
        else:
            raw = await self._local(job, copies, self.keep or not last)
            self.requests += 1
            reading = api_text.read_answer(job, raw, bindings=bindings)
        if reading.issues:
            self.notes.append(f"Request {self.requests}: " + checks.describe(reading.issues))
        return reading.text

    async def _local(self, job, copies, keep):
        settings = self.local
        greedy = settings["temperature"] == 0
        seed = max(self.seed, 0)
        messages = job.messages()
        if not copies.images:
            self._require(self.writer, nodes.valid_writer, "writer_model")
            raw = await asyncio.to_thread(nodes.run_messages, self.writer, messages, greedy, seed, keep,
                                          settings, self.progress, label="MultiClip")
            return qwen_prompt.split_reasoning(raw)[0]
        if self.files is None:
            self._require(self.vision, nodes.valid_captioner, "caption_model")
            choice = nodes._resolve_captioner_choice(self.vision)
            self.files = ((choice.reference, choice.mmproj) if choice.local else
                          await asyncio.to_thread(nodes._ensure_pair, choice.reference, choice.file, choice.mmproj,
                                                  "MultiClip", settings, self.progress))
            check_encoders(self.files[1], {"image"})
        # Reserve space for the guide and projected image tokens as well as the answer.
        visual_tokens = sum(64 + ((x.width + 27) // 28) * ((x.height + 27) // 28) for x in copies.images)
        needed = guide_prompt.context_needed(messages, settings["max_new_tokens"] + visual_tokens)
        if needed > max(self.context, 32768):
            raise ContractError("Reduce image_max_side or video_max_frames, or increase n_ctx in Rewriter Options.")
        self.context = max(self.context, needed)
        runtime = QwenOptions(max_new_tokens=settings["max_new_tokens"], context_size=self.context,
                              temperature=settings["temperature"], top_p=settings["top_p"], top_k=settings["top_k"],
                              repetition_penalty=settings["repetition_penalty"], thinking=False,
                              device=settings["device"], gpu_layers=settings["gpu_layers"],
                              llama_backend=settings["llama_backend"], auto_download=settings["auto_download"])
        body = messages[1]["content"].replace(
            "Only labelled Audio attachments contain sound.", "All sound is supplied via text descriptions.")
        parts = [{"type": "text", "text": body}]
        labels = {entry.slot: entry.label for entry in job.manifest if entry.component == "media"}
        for image in copies.images:
            stamp = getattr(image, "timestamp_seconds", None)
            label = labels[image.slot] + (f" at {stamp:.3f}s in this interval" if stamp is not None else "")
            parts.extend([{"type": "text", "text": label + "\n"}, {"type": "image"}])
        messages[1]["content"] = parts
        text, _, _ = await asyncio.to_thread(qwen_engine.generate_gguf, *self.files, messages, copies.images,
                                             runtime, seed, greedy, keep, self.progress, label="MultiClip")
        return text

    @staticmethod
    def _require(model, validate, name):
        if not model or model == SELECT_MODEL:
            raise ContractError("Choose a local GGUF in " + name + " or select API Writer.")
        valid = validate(model)
        if valid is not True:
            raise ContractError(valid)
