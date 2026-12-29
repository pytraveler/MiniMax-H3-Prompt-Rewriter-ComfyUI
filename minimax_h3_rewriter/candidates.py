"""Creative Candidate Lab. One writer call creates an editable set, never a batch of renders."""

from __future__ import annotations

from dataclasses import dataclass, fields, replace
import hashlib
import json
import re
import time

from . import api_config, guide_prompt
from .api_contract import WriterJob
from .api_text import AnswerError, read_answer

LOCAL = "MiniMaxH3UniversalWriter"
API = "MiniMaxH3ApiUniversalWriter"
TOOLTIP = "Creative Candidate Lab. Empty runs the writer normally. The lab stores editable alternatives in the workflow."
MAX_TEXT = 128_000
_MARK = re.compile(r"(?im)^[ \t]*(?:\*\*)?<<<[ \t]*candidate[ \t]+([0-9]+)[ \t]*>>>(?:\*\*)?[ \t]*\r?$")
_INVALID = "Invalid Candidate Lab data. Clear the set in Candidate Lab and try again."
_INCOMPLETE = ("Candidate Lab did not receive the requested number of complete, distinct alternatives. "
               "Try fewer candidates or a larger output token limit. No second request was made.")


@dataclass(frozen=True)
class CandidateJob(WriterJob):
    """JSON providers return one ordinary H3 object per numbered key."""

    count: int = 2

    def output_schema(self):
        item = super().output_schema()
        keys = [f"candidate_{i + 1}" for i in range(self.count)]
        return {"type": "object", "properties": dict.fromkeys(keys, item),
                "required": keys, "additionalProperties": False}


def _text(value):
    return isinstance(value, str) and 0 < len(value) <= MAX_TEXT and bool(value.strip())


@dataclass(frozen=True)
class Plan:
    mode: str
    task: str
    context: str
    count: int
    ticket: str
    items: tuple = ()
    index: int = 0
    direction: str = ""
    block: str = ""
    captions: str = ""

    def instructions(self, structured=False):
        if self.mode == "replace":
            request = ("Write ONE fresh, complete alternative in the normal output format, with a different "
                       "visual approach. No candidate numbering, commentary or comparison.")
        else:
            request = (f"Write exactly {self.count} distinct, complete alternatives in ONE response. "
                       "Each alternative must stand alone and follow all the requested sections and constraints. "
                       "Vary the staging, framing, movement or light only where the request leaves room. "
                       "Keep all reference labels, identities, dialogue, timing and explicit instructions intact. "
                       "No introduction, comparison or commentary. ")
            if structured:
                request += "Return one JSON object with the numbered keys in the requested schema."
            else:
                marks = ", ".join(f"<<<CANDIDATE {n + 1}>>>" for n in range(self.count))
                request += (f"Start each alternative on a new line with its own exact marker, in order: {marks}. "
                            "Each marker must be on its own line. Begin directly with <<<CANDIDATE 1>>>.")
        if self.direction.strip():
            request += "\nAdditional creative direction from the user:\n" + self.direction.strip()
        return request

    def api_job(self, job):
        structured = job.response_format != "text"
        if structured and self.mode == "generate":
            job = CandidateJob(**{f.name: getattr(job, f.name) for f in fields(WriterJob)}, count=self.count)
        return replace(job, system_prompt=job.system_prompt + "\n\n" + self.instructions(structured))

    def parse(self, raw, job=None):
        if not isinstance(raw, str):
            raise AnswerError(_INCOMPLETE)
        if job is not None and job.response_format != "text":
            if self.mode == "replace":
                return [read_answer(job, raw).text]
            try:
                result = api_config.parse_json(raw)
                keys = [f"candidate_{i + 1}" for i in range(self.count)]
                if not isinstance(result, dict) or set(result) != set(keys):
                    raise AnswerError(_INCOMPLETE)
                texts = [read_answer(job, json.dumps(result[k], ensure_ascii=False)).text for k in keys]
            except (TypeError, ValueError, RecursionError, OverflowError):
                raise AnswerError(_INCOMPLETE) from None
        else:
            matches = list(_MARK.finditer(raw))
            if self.mode == "replace":
                if matches or not _text(raw):
                    raise AnswerError("Candidate Lab expected one complete replacement. Your other cards are unchanged.")
                return [raw.strip()]
            if [m[1] for m in matches] != [str(i + 1) for i in range(self.count)]:
                raise AnswerError(_INCOMPLETE)
            ends = [m.start() for m in matches[1:]] + [len(raw)]
            texts = [raw[m.end():end].strip() for m, end in zip(matches, ends)]
        if not all(map(_text, texts)) or len({" ".join(s.split()) for s in texts}) != self.count:
            raise AnswerError(_INCOMPLETE)
        return texts

    def preview(self, raw, outputs, *, job=None, block="", captions="", references=()):
        """Return just the UI payload. Stop all downstream branches until a card is chosen."""
        from comfy_execution.graph import ExecutionBlocker

        if self.mode == "review":
            items, block, captions = list(self.items), self.block, self.captions
        else:
            items = self.parse(raw, job)
        if self.mode == "replace":
            if " ".join(items[0].split()) in {" ".join(text.split()) for text in self.items}:
                raise AnswerError("The writer repeated an existing candidate. Try another direction or seed.")
            replacement = items[0]
            items = list(self.items)
            items[self.index] = replacement
        refs = [{"kind": kind, "role": role} for kind, role in references]
        state = dict(mode="review", task=self.task, context=self.context, count=self.count,
                     ticket=self.ticket, items=items, block=block, captions=captions, references=refs)
        return {"ui": {"mmx_candidates": [state]}, "result": (ExecutionBlocker(None),) * outputs}


def plan(raw, task, duration, resolution, slots, *, validation="h3", edit_mode="", layout=""):
    if raw == "":
        return None
    if not isinstance(raw, str) or len(raw) > 2_000_000:
        raise ValueError(_INVALID)
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError(_INVALID) from None
    if not isinstance(data, dict):
        raise ValueError(_INVALID)
    mode, count, ticket = data.get("mode"), data.get("count"), data.get("ticket")
    index, direction = data.get("index", 0), data.get("direction", "")
    if (mode not in ("generate", "review", "replace", "use") or type(count) is not int or not 2 <= count <= 4
            or type(index) is not int or not 0 <= index < count
            or not isinstance(ticket, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", ticket)
            or not isinstance(direction, str) or len(direction) > 2000):
        raise ValueError(_INVALID)
    signature = json.dumps([task, float(duration), resolution, list(slots), validation, edit_mode, layout],
                           ensure_ascii=True, sort_keys=True)
    context = hashlib.sha256(signature.encode()).hexdigest()
    items = data.get("items", [])
    block, captions = data.get("block", ""), data.get("captions", "")
    if mode != "generate":
        if (not isinstance(items, list) or len(items) != count or not all(map(_text, items))
                or not all(isinstance(s, str) and len(s) <= MAX_TEXT for s in (block, captions))):
            raise ValueError(_INVALID)
        if data.get("context") != context or data.get("task") != task:
            raise ValueError("The task, timing, layout or references changed. Restore them or create a new set in Candidate Lab.")
    else:
        items, block, captions = [], "", ""
    return Plan(mode, task, context, count, ticket, tuple(items), index, direction, block, captions)


def library_record(body):
    """Save an edited card without changing the last prompt or running the writer."""
    candidate = body.get("candidate")
    if not isinstance(candidate, dict):
        raise ValueError(_INVALID)
    text, task, node = (candidate.get(k) for k in ("text", "task", "node_class"))
    if not _text(text) or task not in guide_prompt.ALL_MODES or node not in (LOCAL, API):
        raise ValueError(_INVALID)
    refs = candidate.get("references", [])
    if not isinstance(refs, list) or len(refs) > 24 or not isinstance(body.get("groups", []), list):
        raise ValueError(_INVALID)
    roles = {"Picture": "image", "Subject": "", "Video": "video", "Audio": "audio"}
    references = []
    for ref in refs:
        if not isinstance(ref, dict) or ref.get("kind") not in ("image", "video", "audio"):
            raise ValueError(_INVALID)
        if not isinstance(ref.get("role"), str) or ref["role"] not in roles:
            raise ValueError(_INVALID)
        references.append({"kind": ref["kind"], "as": roles[ref["role"]]})
    return {"text": text.strip(), "name": str(body.get("name") or "").strip() or "Untitled",
            "description": str(body.get("description") or "").strip(),
            "groups": [str(tag).strip() for tag in body.get("groups", []) if str(tag).strip()],
            "task": task, "node_class": node, "made_at": time.time(),
            "sections": [], "references": references, "about": {"task": task, "source": "Candidate Lab"}}
