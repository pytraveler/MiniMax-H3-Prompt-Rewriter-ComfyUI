"""Creative Candidate Lab: keep selection local and make generation count explicit."""

import json
import sys
import types

import pytest

from test_api_text import ANSWER, SECTIONS, config, node_environment, run_node, writer
from test_api_writer import completion, fake_server, job, local_profile, profiles
from minimax_h3_rewriter import candidates, library


def request(**changes):
    return json.dumps({"mode": "generate", "count": 2, "ticket": "test1", **changes})


def plan(raw, **changes):
    return candidates.plan(raw, "T2VA", 5, "16:9", (), **changes)


@pytest.fixture
def blocker(monkeypatch):
    class Block:
        def __init__(self, message):
            self.message = message

    monkeypatch.setitem(sys.modules, "comfy_execution.graph", types.SimpleNamespace(ExecutionBlocker=Block))
    return Block


def test_plain_markers_and_context(blocker):
    intent = plan(request(count=4, direction="Change the lighting."))
    assert "Change the lighting." in intent.instructions()
    assert "<<<CANDIDATE 4>>>" in intent.instructions()
    raw = "\r\n".join(f"**<<<CANDIDATE {n}>>>**\r\nPrompt {n}" for n in range(1, 5))
    result = intent.preview(raw, 3, block="refs", captions="captions")
    assert len(result["result"]) == 3 and all(isinstance(v, blocker) for v in result["result"])
    state = result["ui"]["mmx_candidates"][0]
    assert state["items"] == [f"Prompt {n}" for n in range(1, 5)]
    assert plan(json.dumps(state)).preview(None, 3)["ui"] == result["ui"]
    state.update(mode="use", index=2)
    selected = plan(json.dumps(state))
    assert selected.block == "refs" and selected.captions == "captions"
    with pytest.raises(ValueError, match="changed"):
        plan(json.dumps(state), edit_mode="Character Replacement")
    with pytest.raises(ValueError, match="changed"):
        candidates.plan(json.dumps(state), "Ref2VA", 5, "16:9", (("ref_0", "Subject", False),))


@pytest.mark.parametrize("bad", [
    "<<<CANDIDATE 1>>>\none\n<<<CANDIDATE 2>>>\ntwo\n<<<CANDIDATE 5>>>\nextra",
    "raw prompt", "<<<CANDIDATE 1>>>\none", "<<<CANDIDATE 1>>>\none\n<<<CANDIDATE 2>>>\n",
    "<<<CANDIDATE 2>>>\nsecond\n<<<CANDIDATE 1>>>\nfirst",
    "<<<CANDIDATE 1>>>\none two\n<<<CANDIDATE 2>>>\none   two",
])
def test_bad_answer_does_not_choose_a_prompt(bad):
    with pytest.raises(ValueError, match="distinct alternatives"):
        plan(request()).parse(bad)


@pytest.mark.parametrize("bad", ["null", "{", "[]", request(count=True), request(count=5),
                                  request(index=-1), request(direction=["abc"]), request(mode="use")])
def test_invalid_workflow_data(bad):
    with pytest.raises(ValueError, match="Invalid Candidate Lab"):
        plan(bad)
    assert plan("") is None


@pytest.mark.parametrize("fmt", ["json_object", "json_schema"])
def test_json_contract(fmt):
    intent = plan(request())
    original = job(response_format=fmt)
    batch = intent.api_job(original)
    assert batch.output_schema()["required"] == ["candidate_1", "candidate_2"]
    assert batch.output_schema()["properties"]["candidate_2"] == original.output_schema()
    data = {"candidate_1": SECTIONS, "candidate_2": dict(SECTIONS, overall_soundscape="Distant rain.")}
    first, second = intent.parse(json.dumps(data), original)
    assert first == ANSWER and "overall_soundscape: Distant rain." in second
    with pytest.raises(ValueError, match="distinct alternatives"):
        intent.parse(json.dumps(dict(data, candidate_2={})), original)


def test_api_generate_regenerate_choose_and_reuse(node_environment, blocker, monkeypatch):
    directory, _ = node_environment
    with fake_server() as api:
        profile = local_profile(api)
        config.save_profiles(profiles.ProfileSet((profile,)), directory)

        def run(raw, **extra):
            return run_node(profile.id, "T2VA", "A cat", "16:9", 5, 1024, system_prompt="My rules",
                            unique_id="lab-test", candidate_lab=raw, repair_once=True, **extra)

        api.body = completion(f"<<<CANDIDATE 1>>>\n{ANSWER}\n<<<CANDIDATE 2>>>\n{ANSWER.replace('cat', 'dog')}")
        result = run(request())
        assert len(result["result"]) == len(writer.MiniMaxH3ApiUniversalWriter.RETURN_TYPES)
        assert all(isinstance(v, blocker) and v.message is None for v in result["result"])
        assert len(api.calls) == 1
        assert "<<<CANDIDATE 2>>>" in api.calls[0]["body"]["messages"][0]["content"]
        state = result["ui"]["mmx_candidates"][0]
        assert run(json.dumps(state))["ui"] == result["ui"]
        assert len(api.calls) == 1
        state["items"][0] = ANSWER.replace("cat", "black cat")
        state.update(mode="replace", index=1, direction="White cat")
        api.body = completion(ANSWER.replace("cat", "white cat"))
        updated = run(json.dumps(state))["ui"]["mmx_candidates"][0]
        assert len(api.calls) == 2 and "White cat" in api.calls[-1]["body"]["messages"][0]["content"]
        assert updated["items"] == [state["items"][0], ANSWER.replace("cat", "white cat")]
        updated.update(mode="use", index=0)
        monkeypatch.setattr(config, "load_profiles", lambda: pytest.fail("A selection read the profile"))
        chosen = run(json.dumps(updated))
        assert chosen[0] == updated["items"][0] and "black cat" in chosen[1]
        assert json.loads(chosen[-2])["requests"] == 0
        assert run(request(), bypass=True)[0] == "A cat"
        assert len(api.calls) == 2


def test_json_api_uses_nested_schema_then_single_object(node_environment, blocker):
    directory, _ = node_environment
    with fake_server() as api:
        profile = local_profile(api)
        config.save_profiles(profiles.ProfileSet((profile,)), directory)

        def run(raw):
            return run_node(profile.id, "T2VA", "A cat", "16:9", 5, 1024, system_prompt="My rules",
                            response_format="json_schema", candidate_lab=raw)["ui"]["mmx_candidates"][0]

        api.body = completion(json.dumps({"candidate_1": SECTIONS,
                                          "candidate_2": dict(SECTIONS, overall_soundscape="Distant rain.")}))
        state = run(request())
        sent = api.calls[0]["body"]
        assert sent["response_format"]["json_schema"]["schema"]["required"] == ["candidate_1", "candidate_2"]
        assert "candidate_2" in sent["messages"][1]["content"]
        state.update(mode="replace", index=0)
        api.body = completion(json.dumps(dict(SECTIONS, overall_soundscape="Heavy rain.")))
        fresh = run(json.dumps(state))
        assert fresh["items"][1] == state["items"][1] and "Heavy rain." in fresh["items"][0]
        assert api.calls[-1]["body"]["response_format"]["json_schema"]["schema"]["required"] == list(SECTIONS)
        assert len(api.calls) == 2


def test_ref2va_preserves_roles_and_rejects_reordered_input(node_environment, blocker):
    directory, _ = node_environment
    with fake_server() as api:
        profile = local_profile(api)
        config.save_profiles(profiles.ProfileSet((profile,)), directory)
        api.body = completion("<<<CANDIDATE 1>>>\nTracking shot.\n<<<CANDIDATE 2>>>\nWide shot.")
        image = types.SimpleNamespace(shape=(1, 64, 64, 3))

        def run(raw, layout):
            return run_node(profile.id, "Ref2VA", "Keep the location.", "16:9", 5, 512,
                            system_prompt="My guide.", media_mode="descriptions", ref_0=image, ref_1=image,
                            reference_layout=layout, reference_descriptions='{"ref_0":"Front","ref_1":"A walk"}',
                            candidate_lab=raw)

        layout = '{"roles":{"ref_1":"Video"}}'
        state = run(request(), layout)["ui"]["mmx_candidates"][0]
        saved = candidates.library_record({"candidate": dict(text=state["items"][1], task=state["task"],
                                                            node_class=candidates.API, references=state["references"])})
        assert library.counted_as(saved["references"]) == ["image", "video"]
        state.update(mode="use", index=1)
        selected = run(json.dumps(state), layout)
        assert selected[0] == "Wide shot." and selected[-1]
        with pytest.raises(ValueError, match="changed"):
            run(json.dumps(state), "{}")
        assert len(api.calls) == 1


def test_api_bad_count_never_triggers_repair(node_environment, blocker):
    directory, _ = node_environment
    with fake_server() as api:
        profile = local_profile(api)
        config.save_profiles(profiles.ProfileSet((profile,)), directory)
        api.body = completion(ANSWER)
        with pytest.raises(ValueError, match="distinct alternatives"):
            run_node(profile.id, "T2VA", "A cat", "16:9", 5, 512, system_prompt="Rules",
                     candidate_lab=request(), repair_once=True)
        assert len(api.calls) == 1


def test_card_can_be_saved_without_touching_last_prompt(node_environment):
    data = {"candidate": {"node_class": candidates.LOCAL, "text": ANSWER, "task": "T2VA"},
            "name": "  A cat  ", "groups": ["Animals"]}
    record = library.add(library.DEFAULT_FILE, candidates.library_record(data))
    stored = library.find(library.DEFAULT_FILE, record["id"])
    assert stored["name"] == "A cat" and stored["text"] == ANSWER
    assert stored["groups"] == ["Animals"] and not stored["sections"]
    data["candidate"]["references"] = ["bogus"]
    with pytest.raises(ValueError, match="Invalid Candidate Lab"):
        candidates.library_record(data)
