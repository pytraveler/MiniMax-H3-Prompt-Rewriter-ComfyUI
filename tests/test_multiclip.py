"""The timeline contract, real writer boundaries and model-free storyboard edits."""

import asyncio
import json

import pytest

from minimax_h3_rewriter import (api_config, api_profiles, library, memory, multiclip as mc,
                                multiclip_engine as engine, multiclip_node as node, ref_edit)
from minimax_h3_rewriter.api_contract import ContractError
from minimax_h3_rewriter.api_multimedia import arrange_references
from minimax_h3_rewriter.multiclip_media import driver

PLAN = '{"global_prompt":"Rain, red coat","beats":["Open the umbrella","Walk"]}'
ANSWER = "integrated_multimodal_description:\n[Shot 1] Rain\noverall_soundscape:\nWind\nnon_diegetic_music:\nNone"


def story():
    value = mc.outline(PLAN, [(0, 120), (120, 288)])
    for clip in value["clips"]:
        clip["prompt"] = ANSWER + "\n" + clip["beat"]
    return value


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setattr(node, "_cancelled", lambda: False)
    monkeypatch.setattr(engine, "_cancelled", lambda: False)
    monkeypatch.setattr(memory, "LAST", {})
    monkeypatch.setattr(node.resident, "settle", lambda keep: [])
    monkeypatch.setattr(node.nodes, "valid_writer", lambda model: True)
    calls = []

    def complete(model, messages, *args, **kwargs):
        calls.append(messages)
        if "one JSON object" in messages[0]["content"]:
            return PLAN
        return ANSWER + f"\ncall {len(calls)}"

    monkeypatch.setattr(node.nodes, "run_messages", complete)

    def invoke(**kwargs):
        fields = dict(task="T2VA", prompt="Rain", system_prompt="My rules", target=mc.PLANNER,
                      resolution="16:9", duration=12., clips=2, backend=engine.LOCAL,
                      writer_model="writer", unique_id="402")
        result = asyncio.run(node.MiniMaxH3MultiClipWriter().execute(**{**fields, **kwargs}))
        return result["result"] if isinstance(result, dict) else result
    return invoke, calls


def test_generate_and_export(run):
    invoke, calls = run
    board, context, multi, windows, report, _ = invoke(external_cameras=True)
    assert len(calls) == json.loads(report)["requests"] == 3
    assert context == "Rain, red coat" and not windows
    assert json.loads(multi) == [x["prompt"] for x in json.loads(board)["clips"]]
    assert all(node.CAMERA in call[0]["content"] for call in calls)
    assert "My rules" in calls[1][0]["content"]
    assert "call 2" in calls[2][1]["content"] and "Walk" in calls[2][1]["content"]
    assert invoke(repeat_last=True, target=mc.LEGACY)[2].startswith("clip_1:\n")
    assert invoke(repeat_last=True, target=mc.GENERIC)[2].startswith("[Clip 1]\n")
    assert invoke(bypass=True, repeat_last=True)[0:3] == ("Rain", "", "Rain")
    assert len(calls) == 3


def test_edit_and_redo(run):
    invoke, calls = run
    board = story()
    text = mc.encode(board)
    assert invoke(action=mc.EDITED, board=text)[0] == text and not calls
    new = json.loads(invoke(action=mc.REDO, board=text, clip_index=2)[0])
    assert len(calls) == 1
    assert new["clips"][0] == board["clips"][0]
    assert new["clips"][1]["clip_id"] == "clip-2"
    assert new["clips"][1]["prompt"] != board["clips"][1]["prompt"]
    assert "Open the umbrella" in calls[0][1]["content"]
    assert json.loads(invoke(repeat_last=True)[0]) == new


def test_library_and_bridge(run, monkeypatch):
    invoke, calls = run
    raw = mc.encode(story())
    monkeypatch.setattr(library, "find", lambda *args: {"text": raw, "node_class": node.NODE})
    result = invoke(library_pick='{"id":"a"}', repeat_last=True)
    assert not calls and json.loads(result[4])["source"] == "library"
    plan, = mc.MiniMaxH3LongMediaPlan().build(result[0])
    assert plan["kind"] == "h3_longmedia_clip_plan" and plan["version"] == 1
    assert [c["duration"] for c in plan["clips"]] == [5, 7]
    assert plan["clips"][0]["prompt"] == json.loads(result[2])[0]
    assert all(c["seed"] is None for c in plan["clips"])


@pytest.mark.parametrize("bad", ["", "[]", "{}", '{"beats":["x"],"global_prompt":"y"}'])
def test_invalid_outline(bad):
    with pytest.raises(ContractError):
        mc.outline(bad, [(0, 12), (12, 24)])


def test_plan_limits_and_corrupt_edits(run):
    invoke, calls = run
    for args in [dict(clips=17), dict(clips=1), dict(duration=1), dict(target=mc.WINDOWS),
                 dict(action=mc.REDO, clip_index=3, board=mc.encode(story()))]:
        with pytest.raises(ValueError):
            invoke(**args)
    assert not calls
    board = story()
    board["clips"][1]["clip_id"] = "clip-1"
    with pytest.raises(ContractError):
        mc.read_board(mc.encode(board))


@pytest.mark.parametrize("frames,count", [(1, 1), (141, 1), (142, 2), (260, 2), (261, 3), (14400, 121)])
def test_windows(frames, count):
    plan = mc.windows(frames)
    assert len(plan) == count and plan[-1][1] == frames
    assert all(b - a == 124 and b - x == 5 for (a, b), (x, _) in zip(plan, plan[1:]))
    with pytest.raises(ContractError):
        mc.windows(mc.MAX_FRAMES + 1)


def test_batch_windows_and_edit(run):
    torch = pytest.importorskip("torch")
    invoke, calls = run
    video = torch.arange(240).view(240, 1, 1, 1).expand(240, 32, 32, 3) / 255
    layout = '{"roles":{"ref_0":"Video"},"off":["ref_2"]}'
    data = dict(ref_0=video, ref_1=video[:1], ref_2="disabled")
    assets = arrange_references(data, layout)
    source = asyncio.run(driver(assets, 24, None))
    assert source.frames == 240
    sliced = source.slice(assets, (119, 240))[0]
    assert sliced.handed is video and torch.equal(sliced.value, video[119:])
    for mode in [ref_edit.MOTION, ref_edit.REPLACE]:
        result = invoke(**data, task="Ref2VA", edit_mode=mode, target=mc.WINDOWS, reference_layout=layout,
                        media_mode="descriptions", reference_descriptions='{"ref_0":"Dance","ref_1":"Actor"}')
        assert len(json.loads(result[3])) == 2 and result[2] == ""
        assert json.loads(result[4])["frames_24fps_exclusive_end"] == [[0, 124], [119, 240]]
        assert mode in calls[-1][0]["content"] and "[119, 240)" in calls[-1][1]["content"]
        assert "first five frames" in calls[-1][1]["content"]
        assert invoke(action=mc.EDITED, board=result[0], target=mc.WINDOWS)[3] == result[3]


def test_real_api_transport(run, monkeypatch):
    from test_api_writer import completion, fake_server, local_profile

    invoke, calls = run
    with fake_server() as api:
        profile = local_profile(api, stream=False)
        monkeypatch.setattr(api_config, "load_profiles", lambda: api_profiles.ProfileSet((profile,)))
        api.body = completion(PLAN)
        original = engine.ApiClient.complete_async

        async def answer(self, job, **kwargs):
            api.body = completion(PLAN if job.validation == "custom" else ANSWER)
            return await original(self, job, **kwargs)
        monkeypatch.setattr(engine.ApiClient, "complete_async", answer)
        result = invoke(backend=engine.API, profile_id=profile.id)
        assert not calls and len(api.calls) == 3 and json.loads(result[2]) == [ANSWER, ANSWER]
        assert api.calls[-1]["body"]["model"] == profile.model
        assert "Walk" in api.calls[-1]["body"]["messages"][1]["content"]
        invoke(backend=engine.API, profile_id=profile.id, repeat_last=True)
        assert len(api.calls) == 3


def test_api_motion_frames_are_window_specific(run, monkeypatch):
    from dataclasses import replace
    from test_api_writer import completion, fake_server, local_profile

    torch = pytest.importorskip("torch")
    invoke, _ = run
    video = torch.zeros((240, 32, 32, 3))
    video[119:] = 1
    with fake_server() as api:
        profile = local_profile(api, stream=False)
        model = replace(profile.capabilities, modalities=frozenset({"text", "image"}))
        profile = replace(profile, capabilities=model)
        monkeypatch.setattr(api_config, "load_profiles", lambda: api_profiles.ProfileSet((profile,)))
        original = engine.ApiClient.complete_async

        async def answer(self, job, **kwargs):
            api.body = completion(PLAN if job.validation == "custom" else ANSWER)
            return await original(self, job, **kwargs)
        monkeypatch.setattr(engine.ApiClient, "complete_async", answer)
        result = invoke(backend=engine.API, profile_id=profile.id, task="Ref2VA", target=mc.WINDOWS,
                        ref_0=video[:1], ref_1=video, reference_layout='{"roles":{"ref_1":"Video"}}',
                        edit_mode=ref_edit.MOTION, video_max_frames=2)
        assert len(json.loads(result[3])) == 2
        pictures = [[p["image_url"]["url"] for p in call["body"]["messages"][1]["content"]
                     if p["type"] == "image_url"] for call in api.calls]
        assert len(pictures) == 3 and pictures[0] == pictures[1]
        assert pictures[1][0] == pictures[2][0] and pictures[1][1] != pictures[2][1]


def test_component_video_and_audio_slice():
    from types import SimpleNamespace
    torch = pytest.importorskip("torch")
    images = torch.zeros((300, 8, 8, 3))
    sound = torch.arange(160000).view(1, 1, -1)
    obj = SimpleNamespace(get_components=lambda: SimpleNamespace(
        images=images, frame_rate=30, audio={"waveform": sound, "sample_rate": 16000}))
    assets = arrange_references({"ref_0": obj}, '{"sound":["ref_0"]}')
    source = asyncio.run(driver(assets, 24, None))
    assert source.frames == 240
    sliced = source.slice(assets, (119, 240))[0].value.get_components()
    assert len(sliced.images) == 151
    assert sliced.audio["waveform"][0, 0, 0].item() == round(119 / 24 * 16000)


@pytest.mark.parametrize("task,count", [("I2VA", 1), ("L2VA", 1), ("FL2VA", 2)])
def test_picture_tasks(run, task, count):
    torch = pytest.importorskip("torch")
    invoke, calls = run
    data = {f"ref_{i}": torch.zeros((1, 16, 16, 3)) for i in range(count)}
    invoke(**data, task=task, media_mode="descriptions", reference_descriptions=json.dumps({k: "Park" for k in data}))
    assert all(f"task: {task}" in call[1]["content"] for call in calls)
    assert all("Park" in call[1]["content"] for call in calls)


@pytest.mark.parametrize("mode", [ref_edit.SUBJECT, ref_edit.REMAKE, ref_edit.REPLACE, ref_edit.KEEP_CLOTHING])
def test_shared_picture_roles_reach_outline_windows_and_redo(run, mode):
    torch = pytest.importorskip("torch")
    invoke, calls = run
    frames = torch.zeros(240, 32, 32, 3)
    args = dict(ref_0=frames, ref_1=frames[:1], ref_2=frames[:1], task="Ref2VA", edit_mode=mode,
                target=mc.WINDOWS, media_mode="descriptions",
                reference_layout='{"roles":{"ref_0":"Video"},"subjects":{"ref_1":"the bag","ref_2":"the bag"}}',
                reference_descriptions='{"ref_0":"Walk","ref_1":"Front","ref_2":"Side"}')
    generated = invoke(**args)
    assert len(calls) == 3
    assert "one JSON object" in calls[0][0]["content"] and mode in calls[0][1]["content"]
    assert "subject_definitions" not in calls[0][1]["content"]
    redone = invoke(**args, action=mc.REDO, board=generated[0], clip_index=2)
    assert len(calls) == 4 and json.loads(redone[3])[0] == json.loads(generated[3])[0]
    for request in calls:
        assert "<Subject 1> is the bag from <Picture 1> and <Picture 2>." in request[1]["content"]
    assert all(mode in request[0]["content"] for request in calls[1:])


def test_grouping_pictures_alone_does_not_require_a_driver(run):
    torch = pytest.importorskip("torch")
    invoke, calls = run
    pic = torch.zeros(1, 32, 32, 3)
    invoke(task="Ref2VA", ref_0=pic, ref_1=pic, media_mode="descriptions",
           reference_layout='{"subjects":{"ref_0":"a bag","ref_1":"a bag"}}',
           reference_descriptions='{"ref_0":"Front","ref_1":"Side"}')
    assert all("<Subject 1> is a bag from <Picture 1> and <Picture 2>." in pair[1]["content"] for pair in calls)
