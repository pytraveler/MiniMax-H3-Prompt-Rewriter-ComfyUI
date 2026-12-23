"""Bounded views into Video 1. Preserve original media for downstream consumers."""

from __future__ import annotations

import asyncio
import math
from dataclasses import dataclass, replace
from types import SimpleNamespace

from . import api_multimedia as media
from .api_contract import ContractError
from .multiclip import FPS, MAX_FRAMES


@dataclass
class FileWindow:
    video: object
    start: float
    duration: float

    def get_stream_source(self):
        getter = getattr(self.video, "get_stream_source", None)
        return getter() if callable(getter) else self.video._VideoFromFile__file

    def get_active_trim_window(self):
        return self.start, self.duration


@dataclass
class ComponentWindow:
    components: object

    def get_components(self):
        return self.components


@dataclass
class Driver:
    asset: object
    frames: int
    start: float = 0
    components: object = None

    def slice(self, assets, span):
        a, b = span
        if not 0 <= a < b <= self.frames:
            raise ContractError("The clip extends beyond Video 1. Shorten the timeline or use LightX2V Windows.")
        if self.components is None:
            value = FileWindow(self.asset.value, self.start + a / FPS, (b - a) / FPS)
        else:
            c = self.components
            rate = float(c.frame_rate)
            start = min(len(c.images) - 1, round(a * rate / FPS))
            value = c.images[start:max(start + 1, round(b * rate / FPS))]
            if self.asset.spec.kind == "video":
                audio = getattr(c, "audio", None) if self.asset.spec.clip_audio else None
                if audio is not None:
                    scale = audio["sample_rate"] / FPS
                    audio = {"sample_rate": audio["sample_rate"],
                             "waveform": audio["waveform"][..., round(a * scale):round(b * scale)]}
                value = ComponentWindow(SimpleNamespace(images=value, frame_rate=rate, audio=audio))
        return tuple(replace(x, value=value) if x is self.asset else x for x in assets)


async def driver(assets, batch_fps, cancelled):
    asset = next((x for x in assets if x.spec.role == "Video"), None)
    if asset is None or asset.spec.refmod:
        raise ContractError("Connect a VIDEO or an IMAGE batch marked Video as Video 1. "
                            "RefMods may accompany the driver.")
    value = asset.value
    c = (SimpleNamespace(images=value, frame_rate=batch_fps) if asset.spec.kind == "image"
         else media._components(value))
    start = 0.0
    if c is not None:
        fps = float(c.frame_rate)
        count = len(c.images)
    else:
        start, duration = media._trim(value)
        with media._container(value) as container:
            if not container.streams.video:
                raise ContractError("Video 1 has no video stream.")
            stream = container.streams.video[0]
            fps = float(stream.average_rate or stream.guessed_rate or 0)
            count = stream.frames
            if not count:
                count = 0
                for _ in container.decode(stream):
                    media._checkpoint(cancelled)
                    count += 1
                    if count > (start + (duration or MAX_FRAMES / FPS)) * fps + 1:
                        break
                    if count % 16 == 0:
                        await asyncio.sleep(0)
            count = max(0, count - round(start * fps))
            if duration:
                count = min(count, round(duration * fps))
    if not math.isfinite(fps) or fps <= 0 or count <= 0:
        raise ContractError("Video 1 requires frames and a positive frame rate.")
    return Driver(asset, max(1, math.floor(count * (FPS / fps) + 0.5)), start, c)
