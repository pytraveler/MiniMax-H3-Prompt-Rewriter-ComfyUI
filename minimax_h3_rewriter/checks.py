"""Checking a finished rewrite against the rules H3 actually reads by.

The writers put the format in the model -- trained into a LoRA, or carried by
the guide in the system prompt -- and until now nothing looked at what came
back beyond which fields it filled. This module is that look: pure text in,
a list of findings out, no model and no ComfyUI anywhere in it.

Every rule here is a rule of the MiniMax prompt-writing guides, not a style
preference: shot numbering, cut times inside the duration, dialogue markup,
reference tags that point at media the task can or does have. Findings are
said, never enforced -- a prompt that trips a rule still ships, because the
model is sometimes right to bend one and the person is the judge. Warnings
are things H3 will likely misread; notes are things the guide merely suggests.

One rule is not the guides': ``_embeddings`` reads a prompt against ComfyUI's
tokenizer rather than against MiniMax's advice. It is here anyway because the
failure it catches is the same shape as all the others -- something the model
never sees, with nothing in the output to say so -- and because a person
looking for why an effect did nothing looks at the self-check first.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .embeddings import IDENTIFIER, NAMES as EFFECT_NAMES
from .fields import body_field

WARN = "warn"
INFO = "info"

REPORT_ALL = "warnings and notes"
REPORT_WARNINGS = "warnings only"
REPORT_NONE = "off"
REPORT_LEVELS = (REPORT_ALL, REPORT_WARNINGS, REPORT_NONE)


def reportable(issues, setting: str = REPORT_ALL) -> list:
    """The findings this setting wants said. Unknown settings report everything.

    An unreadable setting reporting everything is deliberate: a stale workflow
    or a typo should leave the check louder than intended, never silent.
    """
    if setting == REPORT_NONE:
        return []
    if setting == REPORT_WARNINGS:
        return [issue for issue in issues if issue.level == WARN]
    return list(issues)


@dataclass(frozen=True)
class Issue:
    level: str
    message: str
    code: str = ""


TASK_ALIASES = {
    "t2va": "t2va", "t2av": "t2va",
    "i2va": "i2va", "i2av": "i2va",
    "fl2va": "fl2va", "fl2av": "fl2va", "flf2va": "fl2va", "flf2av": "fl2va",
    "l2va": "l2va", "l2av": "l2va",
    "ref2va": "ref2va", "ref2av": "ref2va", "ref": "ref2va",
}

CAPACITY = {
    "t2va": {"Picture": 0, "Video": 0, "Audio": 0},
    "i2va": {"Picture": 1, "Video": 0, "Audio": 0},
    "l2va": {"Picture": 1, "Video": 0, "Audio": 0},
    "fl2va": {"Picture": 2, "Video": 0, "Audio": 0},
    "ref2va": {"Picture": 9, "Video": 3, "Audio": 3},
}

CITABLE = dict(CAPACITY, ref2va={"Picture": 9, "Video": 3, "Audio": 6})

KIND_TAG = {"image": "Picture", "video": "Video", "audio": "Audio"}
TAG_KIND = {word: kind for kind, word in KIND_TAG.items()}

REFERENCE_ASPECT_LIMIT = 4

ALIGNMENT_PHRASE = {
    "i2va": "fully referenced",
    "fl2va": "aligns with",
    "l2va": "aligns with",
}

TAG = re.compile(r"<(Picture|Video|Audio)\s+(\d+)>")
FRAME_ALIGNMENT = re.compile(r"\bPicture (\d+) \(from \[?Shot \d+\]?\) aligns with")
ASSET_LINE = re.compile(
    r"^[ \t]*(?:(?:[-*]|\d+[.)])[ \t]+)?<?(Subject|Picture|Video|Audio)[ \t]*(\d+)\b",
    re.IGNORECASE | re.MULTILINE,
)
SHOT = re.compile(r"\[Shot\s+(\d+)\]\s*(?:[Aa]t\s+(\d{1,2}):(\d{2}(?:\.\d{1,3})?))?")
DIALOGUE = re.compile(r"<d>(.*?)</d>", re.DOTALL)
LANGUAGE = re.compile(r"^\s*\[[A-Za-z]")
SUBJECT = re.compile(r"<Subject\s+(\d+)>")
RUN = re.compile(r"([^\s])\1{79,}")

ANY_EMBEDDING = re.compile(r"embedding:\S+", re.IGNORECASE)

REF_WORDS = (350, 500)

LOOP_TAIL = 1500
LOOP_PERIOD = 120
LOOP_SPAN = 240
LOOP_REPEATS = 4


def _repeated_suffix(tail: str, period: int) -> int:
    """How many trailing characters of ``tail`` repeat with this period.

    Zero when the last block does not repeat at all, otherwise the length of
    the run including the block that starts it.
    """
    span = 0
    limit = len(tail) - period
    while span < limit and tail[-1 - span] == tail[-1 - span - period]:
        span += 1
    return span + period if span else 0


def looping(text: str):
    """The unit an answer has got stuck repeating and how far it runs, or None.

    Two shapes, and it is worth being honest that they are two shapes rather
    than a general theory of degeneration: a fixed unit cycling at the end,
    which is "shot 1 shot 1 shot 1", and a single character running long, which
    is "000000000". A sentence that comes back every 137 characters is past
    ``LOOP_PERIOD`` and will not be found; a drift like "shot 1 shot 2 shot 3"
    has no exact period and will not be found either.

    The thresholds are what keeps a legitimately repetitive format out of it.
    Four repeats of a block over at least 240 characters is far past anything
    the prompt guides ask for: the retention analysis lists ``<Subject 1>``,
    ``<Subject 2>`` and so on, and the changing digit breaks the period after
    sixty-odd characters. The smallest period wins, so a run of one character
    is reported as that character rather than as some multiple of it.

    Embedding tokens are taken out before any of that. A prompt carrying ten
    effects is ``embedding:a embedding:b ...`` -- a fixed unit at a short
    period, which is exactly the shape this looks for, and the finding is not
    merely a spurious warning: ``looping`` is a live stop condition for all
    three engines, and "loop" is in ``repair.FIXABLE``, so a false positive
    burns a whole extra generation on text that was right. Each token leaves
    its own trailing space behind, so two hundred of them make two hundred
    spaces -- under ``LOOP_SPAN``, and not a repeat anybody would report.
    """
    text = ANY_EMBEDDING.sub("", text or "")
    tail = text.rstrip()[-LOOP_TAIL:]
    for period in range(1, min(LOOP_PERIOD, len(tail) // LOOP_REPEATS) + 1):
        span = _repeated_suffix(tail, period)
        if span >= LOOP_SPAN and span // period >= LOOP_REPEATS:
            return tail[-period:], span
    match = RUN.search(text)
    if match:
        return match.group(1), len(match.group(0))
    return None


def over_capacity(task, counts: dict) -> list[tuple]:
    """Which reference kinds this task cannot take as many of as are offered.

    The same numbers ``_tags`` reads a finished answer by, asked before anything
    runs. A tenth picture is not a stylistic matter: H3 has nowhere to put it,
    so a node holding one is better stopped than described.

    ``counts`` is keyed by tag word -- Picture, Video, Audio. Words the task has
    no ceiling for, Subject among them, are not this rule's business.

    Findings come back as ``(word, offered, allowed)`` rather than as sentences,
    because the nodes that ask do not share a vocabulary: one calls the task
    Ref2VA and points at a strip, the other calls it Ref2AV and points at
    squares. The numbers are this module's; the wording is theirs.
    """
    capacity = CAPACITY.get(normalize(task))
    if not capacity:
        return []
    return [
        (word, count, capacity[word])
        for word, count in sorted(counts.items())
        if word in capacity and count > capacity[word]
    ]


def audio_only(task, counts: dict) -> bool:
    """Is this a Ref2VA whose references are sounds and nothing else?

    LightX2V's MiniMax-H3 runner refuses such a set outright -- "ref2av does
    not allow audio-only references" -- while ComfyUI's MiniMaxH3ReferenceToVideo
    does not check and runs it. So this is a question for a notice, not for a
    refusal: the writer is not the one that decides what the generator takes.

    ``counts`` is keyed by tag word, as for ``over_capacity``. Every word that
    is not Audio is something to see -- a Subject among them, because the
    generator receives a subject as one more picture.
    """
    if normalize(task) != "ref2va" or not counts.get("Audio"):
        return False
    return not any(count for word, count in counts.items() if word != "Audio")


def out_of_shape(width, height) -> bool:
    """Is a reference frame narrower or wider than the 1:4 to 4:1 H3 takes?

    LightX2V refuses a reference picture or clip past either end; ComfyUI's
    node scales it without checking. Integer comparison, the same as the
    runner's own, so a frame exactly at 4:1 is still inside.
    """
    width, height = int(width), int(height)
    if width <= 0 or height <= 0:
        return False
    limit = REFERENCE_ASPECT_LIMIT
    return width > limit * height or height > limit * width


def normalize(task) -> str:
    return TASK_ALIASES.get(str(task or "").strip().lower(), "")


def block_kinds(block: str) -> list[str]:
    """The kinds a reference block tells the writer it was given, one per label.

    For ``review``'s ``having``, read off the block rather than off the sockets,
    because the block is what the writer was shown. A picture whose badge makes
    it a clip is ``Video N`` there, one made a subject is ``Subject N`` and no
    asset at all, and labels carried in on 'previous' count as much as the
    node's own. Counting sockets called a correct ``<Video 2>`` a mistake and a
    ``<Picture 5>`` that was never written uncited -- and 'fix_once' would have
    rewritten the answer to agree.
    """
    seen = {}
    for match in ASSET_LINE.finditer(block or ""):
        kind = TAG_KIND.get(match.group(1).capitalize())
        if kind:
            seen[(kind, int(match.group(2)))] = kind
    return list(seen.values())


def typed_kinds(block: str):
    """``block_kinds`` for a block a person typed, or None when none of it reads.

    The Ref2VA writer gets its block as text, in whatever shape the person wrote
    it -- ``Picture 1:``, ``<Picture 1> is ...``, a bulleted list. A line is read
    as an asset when it starts with a label. A block where no line does says
    nothing about what the writer was shown, which is not the same as saying it
    was shown nothing: an empty list would make every tag in the answer a phantom,
    and 'fix_once' would spend a generation rewriting a correct answer.
    """
    if not ASSET_LINE.search(block or ""):
        return None
    return block_kinds(block)


def review(
    text: str,
    sections: dict,
    names: tuple,
    task="",
    duration=None,
    having=None,
    bindings=(),
) -> list:
    """Everything worth saying about one answer, worst first.

    ``sections`` and ``names`` are what the caller already split the answer
    into; ``having`` is the kinds of reference the node was actually shown
    (None when it cannot know, as on the text-only writers, which skips the
    connected-versus-cited rules but not the task-capacity ones).
    """
    if not (text or "").strip():
        return [Issue(WARN, "the answer is empty", "empty")]

    wanted = normalize(task)
    body = str(sections.get(body_field(names)) or "")

    issues = []
    issues += _loop(text)
    issues += _embeddings(text)
    issues += _fields(sections, names)
    issues += _alignment(text, wanted)
    issues += _shots(body, duration)
    issues += _dialogue(body)
    issues += _tags(text, wanted, having)
    if wanted == "ref2va":
        issues += _subjects(sections)
        if bindings:
            issues += _bindings(sections.get("subject_definitions", ""), bindings)
        issues += _length(body)
    issues.sort(key=lambda issue: issue.level != WARN)
    return issues


def describe(issues) -> str:
    """The findings as a caption block, empty when there are none."""
    if not issues:
        return ""
    warnings = sum(1 for issue in issues if issue.level == WARN)
    notes = len(issues) - warnings
    counts = [
        part
        for part in (
            f"{warnings} warning(s)" if warnings else "",
            f"{notes} note(s)" if notes else "",
        )
        if part
    ]
    head = "self-check: " + ", ".join(counts)
    lines = [
        ("! " if issue.level == WARN else "- ") + issue.message for issue in issues
    ]
    return "\n".join([head] + lines)


def _loop(text) -> list:
    """A generation that stopped writing and started cycling.

    Said first, and said as a fact about the text rather than as advice: this
    rule also reads prompts a person typed into the library and prompts the
    check node was handed, where no model ran and there is no knob to turn.
    What to do about it depends on which engine produced it, and that is the
    caller's business, not this module's.
    """
    found = looping(text)
    if not found:
        return []
    unit, span = found
    shown = " ".join(unit.split())[:40]
    if not shown:
        return []
    return [
        Issue(
            WARN,
            f'the answer gets stuck repeating "{shown}" for {span:,} characters '
            "and gets no further",
            "loop",
        )
    ]


def _embeddings(text) -> list:
    """Effect tokens that ComfyUI will drop without saying so.

    Read against ``comfy/sd1_clip.py`` rather than against the prompt guides.
    Three ways a token that looks right is not one, and all three fail the same
    way: the tokenizer writes one line to the console and the video generates
    without the effect, looking exactly like a prompt that never asked for it.

    The whole text is read, head included. A token above the first field label
    is in an odd place, but it is in the prompt, and this rule's job is to say
    whether it will work rather than whether it is well placed.
    """
    issues = []
    capitalised, glued, stopped, unknown = [], [], [], []

    for match in ANY_EMBEDDING.finditer(text or ""):
        word = match.group(0)
        name = word[len(IDENTIFIER):]

        if not word.startswith(IDENTIFIER):
            capitalised.append(word)
            continue
        if match.start() and not text[match.start() - 1].isspace():
            glued.append(word)
            continue
        if name.endswith("."):
            stopped.append(word)
            continue
        if name.rstrip(",") not in EFFECT_NAMES:
            unknown.append(name.rstrip(","))

    if capitalised:
        issues.append(Issue(
            WARN,
            f"{_said(capitalised)} -- the check for an embedding is case-sensitive, so a "
            "capital E means the token is read as ordinary words and the effect never arrives",
            "embedding",
        ))
    if glued:
        issues.append(Issue(
            WARN,
            f"{_said(glued)} -- an embedding token is only recognised after a space or at the "
            "very start of the prompt, and this one is stuck to the character before it",
            "embedding",
        ))
    if stopped:
        issues.append(Issue(
            WARN,
            f"{_said(stopped)} -- the name ends in a full stop, which is looked for on disk as "
            "part of the file name. A trailing comma is stripped by ComfyUI and forgiven; a full "
            "stop is only forgiven on Windows, where the path layer drops it, so this prompt "
            "works there and quietly loses the effect on Linux and macOS",
            "embedding",
        ))
    if unknown:
        issues.append(Issue(
            INFO,
            f"{_said(unknown)} -- not one of MiniMax-H3's ten effects. Fine if it is your own "
            "textual inversion; otherwise check the spelling, because a name with no file "
            "behind it is dropped in silence",
            "embedding",
        ))
    return issues


def _said(words) -> str:
    """Up to three offenders, listed once each, in the order they appear."""
    seen = list(dict.fromkeys(words))
    shown = ", ".join(f"'{word}'" for word in seen[:3])
    return shown if len(seen) <= 3 else f"{shown} and {len(seen) - 3} more"


def _fields(sections, names) -> list:
    absent = [name for name in names if not str(sections.get(name) or "").strip()]
    if not absent:
        return []
    return [
        Issue(
            WARN,
            f"{len(absent)} field(s) missing from the answer: {', '.join(absent)} -- "
            "lower the temperature, or try a larger writer model",
            "fields",
        )
    ]


def _alignment(text, wanted) -> list:
    phrase = ALIGNMENT_PHRASE.get(wanted)
    if phrase and phrase not in text:
        return [
            Issue(
                WARN,
                f"no alignment line -- {wanted.upper()} prompts open with the fixed "
                "sentence telling H3 where the reference frames land",
   
            "alignment",
        )
        ]
    return []


def _shots(body, duration) -> list:
    """Shot structure: numbering, cut times, and both against the duration.

    Only new shot numbers advance the sequence; a smaller number later in the
    text is a back-reference inside a sentence and none of this rule's business.
    """
    if not body:
        return []
    issues = []
    if "[Shot 1]" not in body:
        issues.append(
            Issue(WARN, "the description has no [Shot 1] -- shots are how H3 reads structure", "shots")
        )
        return issues

    highest = 0
    last_cut = -1.0
    unstamped = []
    limit = None
    try:
        limit = float(duration) if duration else None
    except (TypeError, ValueError):
        pass

    for match in SHOT.finditer(body):
        number = int(match.group(1))
        if number <= highest:
            continue
        if number > highest + 1:
            issues.append(
                Issue(WARN, f"shot numbering jumps from {highest} to {number}", "shots")
            )
        highest = number

        stamped = match.group(2) is not None
        if number == 1:
            if stamped:
                issues.append(
                    Issue(WARN, "[Shot 1] carries a cut time -- the guide leaves the first shot unstamped", "shots")
                )
            continue
        if not stamped:
            unstamped.append(number)
            continue
        cut = int(match.group(2)) * 60 + float(match.group(3))
        if cut <= last_cut:
            issues.append(
                Issue(WARN, f"[Shot {number}] cut time is not later than the previous one", "shots")
            )
        if limit and cut >= limit:
            issues.append(
                Issue(WARN, f"[Shot {number}] cuts at {cut:g}s, past the {limit:g}s end", "shots")
            )
        last_cut = max(last_cut, cut)

    if unstamped:
        listed = ", ".join(f"[Shot {n}]" for n in unstamped)
        issues.append(
            Issue(WARN, f"{listed} missing the 'At MM:SS.mmm' cut time a later shot opens with", "shots")
        )
    return issues


def _dialogue(body) -> list:
    issues = []
    opened = body.count("<d>")
    closed = body.count("</d>")
    if opened != closed:
        issues.append(
            Issue(WARN, f"<d> tags are unbalanced: {opened} opened, {closed} closed", "dialogue")
        )
    for match in DIALOGUE.finditer(body):
        if not LANGUAGE.match(match.group(1)):
            spoken = " ".join(match.group(1).split())[:40]
            issues.append(
                Issue(WARN, f"a <d> block has no [Language] tag: \"{spoken}...\"", "dialogue")
            )
    return issues


def _tags(text, wanted, having) -> list:
    """Reference tags against what the task takes and what the node was shown."""
    capacity = CITABLE.get(wanted)
    cited = {}
    # Wuli-art's FL2AV template spells the alignment labels without angle brackets.
    if wanted in ("fl2va", "l2va") and text.startswith("How the reference pictures align with the target video"):
        for match in FRAME_ALIGNMENT.finditer(text.partition("\n")[0]):
            cited["Picture"] = max(cited.get("Picture", 0), int(match[1]))
    for match in TAG.finditer(text):
        word, number = match.group(1), int(match.group(2))
        cited[word] = max(cited.get(word, 0), number)

    issues = []
    if capacity:
        for word, top in sorted(cited.items()):
            allowed = capacity.get(word, 0)
            if allowed == 0:
                issues.append(
                    Issue(
                        WARN,
                        f"<{word} {top}> is cited, but {wanted.upper()} has no "
                        f"{word.lower()} references",
                         "tags",
                    )
                )
            elif top > allowed:
                span = f"1-{allowed}" if allowed > 1 else "1"
                issues.append(
                    Issue(
                        WARN,
                        f"<{word} {top}> is cited, but {wanted.upper()} only takes "
                        f"{word.lower()} {span}",
                         "tags",
                    )
                )

    if having is None:
        return issues

    shown = {}
    for kind in having:
        word = KIND_TAG.get(str(kind or ""))
        if word:
            shown[word] = shown.get(word, 0) + 1

    for word, top in sorted(cited.items()):
        allowed = capacity.get(word, 0) if capacity else top
        if allowed and top > shown.get(word, 0):
            issues.append(
                Issue(
                    WARN,
                    f"<{word} {top}> is cited, but only {shown.get(word, 0)} "
                    f"{word.lower()}(s) reached this node",
                     "tags",
                )
            )

    uncited = []
    for word, count in sorted(shown.items()):
        allowed = capacity.get(word, count) if capacity else count
        for number in range(1, min(count, allowed) + 1):
            if number > cited.get(word, 0):
                uncited.append(f"<{word} {number}>")
    if uncited:
        issues.append(
            Issue(
                WARN,
                f"{', '.join(uncited)} connected but never cited -- the model still "
                "receives it, with no say in what it is for",
                 "tags",
            )
        )
    return issues


def _bindings(definitions, bindings) -> list:
    """Check that the requested views are cited together under their assigned subject."""
    cited = {}
    for line in (definitions or "").splitlines():
        subject = SUBJECT.search(line)
        if subject and not TAG.search(line[:subject.start()]):
            views = {int(n) for role, n in TAG.findall(line) if role == "Picture"}
            cited.setdefault(int(subject[1]), []).append(views)
    issues = []
    for binding in bindings:
        expected = set(binding.pictures)
        if not any(expected <= views for views in cited.get(binding.subject, ())):
            pictures = " and ".join(f"<Picture {n}>" for n in binding.pictures)
            issues.append(Issue(WARN, f"In subject_definitions define <Subject {binding.subject}> with {pictures} "
                                "together on one line.", "subjects"))
    return issues


def _subjects(sections) -> list:
    """Every defined subject owes the retention analysis a line."""
    defined = set(SUBJECT.findall(str(sections.get("subject_definitions") or "")))
    retained = set(SUBJECT.findall(str(sections.get("retention_analysis") or "")))
    missing = sorted(defined - retained, key=int)
    if not missing:
        return []
    listed = ", ".join(f"<Subject {n}>" for n in missing)
    return [Issue(WARN, f"{listed} defined but absent from retention_analysis", "subjects")]


def _length(body) -> list:
    words = len(body.split())
    low, high = REF_WORDS
    if words and not low <= words <= high:
        return [
            Issue(
                INFO,
                f"detailed_description is {words} words; the guide suggests {low}-{high}",
                 "length",
            )
        ]
    return []
