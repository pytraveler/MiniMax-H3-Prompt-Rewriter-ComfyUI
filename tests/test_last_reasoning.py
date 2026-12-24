"""Issue #25: a failed generation can be inspected without returning an answer."""

import asyncio
import json
import sys
from types import SimpleNamespace

import pytest

from test_api_stream import chunk, events, offer
from test_api_text import ANSWER, config, node_environment, run_node
from test_api_writer import SECRET, client, completion, fake_server, http_client, job, local_profile, profiles
from minimax_h3_rewriter import memory, qwen_engine, qwen_models, qwen_node, reasoning
from minimax_h3_rewriter.qwen_options import QwenOptions


@pytest.fixture
def sent(monkeypatch):
    delivered = []

    def send(event, data, sid):
        assert event == reasoning.EVENT and sid == "origin"
        delivered.append(data)

    monkeypatch.setattr(reasoning, "_recipient", lambda: (SimpleNamespace(send_sync=send), "origin"))
    monkeypatch.setattr(memory, "LAST", {})
    yield delivered
    assert reasoning.current() is None


def test_qwen_budget_failure_preserves_the_whole_gguf_stream_and_last_answer(sent, monkeypatch):
    sample = "example " * 500
    node = qwen_node.MiniMaxH3QwenRewriter()
    monkeypatch.setattr(qwen_models, "resolve", lambda _: qwen_models.Choice("dummy", "gguf", "FL2VA"))
    monkeypatch.setattr(qwen_models, "ensure", lambda *_: ("model", "proj"))
    monkeypatch.setattr(qwen_engine.runner, "interrupted", lambda: False)

    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def __iter__(self):
            yield from events(chunk(reasoning_content=sample[:2200]), chunk(reasoning=sample[2200:]),
                              chunk(finish="length"), {"choices": [], "usage": {"completion_tokens": 1024}}).splitlines()

    def generate(_choice, _files, request, images, options, seed, greedy, _keep, progress):
        return qwen_engine._ask(SimpleNamespace(base="http://127.0.0.1"), request, images, options,
                                seed, greedy, progress)

    monkeypatch.setattr(qwen_engine.urllib.request, "urlopen", lambda *_a, **_kw: Reply())
    monkeypatch.setattr(qwen_engine, "generate", generate)
    kept = memory.keep("42", qwen_node.NODE, ("Good prompt",), {})
    args = dict(unique_id="42", reference_layout="{}", task="T2VA", resolution="16:9",
                duration=5., model="Qwen", prompt="Test", system_prompt="Test guide.",
                extra_pnginfo={"workflow": {"id": "test", "unrelated": "never sent"}},
                options=QwenOptions(max_new_tokens=1024, auto_download=False))
    with pytest.raises(RuntimeError, match="Last reasoning") as error:
        asyncio.run(node.execute(**args))
    assert sample not in str(error.value)
    assert sent == [dict(node="42", type=qwen_node.NODE, workflow="test", model="Qwen",
                         text=sample, truncated=False, tokens=1024, status="limit")]
    assert memory.recall("42") is kept
    assert asyncio.run(node.execute(**args, bypass=True))[0] == "Test"
    assert asyncio.run(node.execute(**args, repeat_last=True, keep_model_loaded=True))[0] == "Good prompt"
    assert len(sent) == 1


def test_dropped_gguf_stream_recovers_only_the_tagged_thought(sent, monkeypatch):
    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def __iter__(self):
            yield from events(chunk("<think>example</think>unfinished answer"), done=False).splitlines()
            raise OSError("Disconnected")

    monkeypatch.setattr(qwen_engine.runner, "interrupted", lambda: False)
    monkeypatch.setattr(qwen_engine.urllib.request, "urlopen", lambda *_a, **_kw: Reply())
    with pytest.raises(RuntimeError, match="stopped answering"):
        with reasoning.capture("1", qwen_node.NODE, "test"):
            qwen_engine._ask(SimpleNamespace(base="http://127.0.0.1", tail=lambda: ""), [], [],
                             QwenOptions(), 0, False, SimpleNamespace(text=lambda *_: None))
    assert sent[0]["text"] == "example" and sent[0]["status"] == "failed"


def test_native_qwen_interrupt_keeps_only_the_decoded_reasoning(sent, monkeypatch):
    class InterruptProcessingException(Exception):
        pass

    def stop(*args, on_stream_end):
        on_stream_end("first words", 3, False)
        raise InterruptProcessingException()

    class Processor:
        def apply_chat_template(self, *args, **kwargs):
            return "request"

        def __call__(self, **kw):
            return {"input_ids": SimpleNamespace(shape=(1, 10))}

    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(set_seed=lambda *_: None))
    monkeypatch.setattr(qwen_engine.engine, "load", lambda *_: (None, None))
    monkeypatch.setattr(qwen_engine.engine, "unload", lambda: None)
    monkeypatch.setattr(qwen_engine.engine, "processor", Processor)
    monkeypatch.setattr(qwen_engine.engine, "_to_device", lambda x, _: x)
    monkeypatch.setattr(qwen_engine.engine, "_run", stop)
    with pytest.raises(InterruptProcessingException):
        with reasoning.capture("1", qwen_node.NODE, "test"):
            qwen_engine._native("path", [], [], QwenOptions(), 0, False, False, None)
    assert sent[0]["text"] == "first words"
    assert sent[0]["status"] == "interrupted" and sent[0]["tokens"] == 3


@pytest.mark.parametrize("stream", [True, False])
def test_api_budget_failure_leaves_repeat_last_intact(sent, node_environment, stream):
    directory, messages = node_environment
    args = dict(task="T2VA", prompt="test", resolution="16:9", duration=5.,
                system_prompt="test guide", unique_id="12:7", validation="custom")
    with fake_server() as api:
        profile = local_profile(api, stream=stream)
        config.save_profiles(profiles.ProfileSet((profile,)), directory)
        api.body = completion("Good prompt", reasoning_content="first")
        good = run_node(profile.id, **args)
        assert good[0] == "Good prompt" and good[-4] == "first"
        assert sent[0]["text"] == "first" and sent[0]["status"] == "completed"
        if stream:
            offer(api, events(chunk(reasoning_content="second "), chunk(reasoning_content="attempt"),
                              chunk("private partial", finish="length"),
                              {"choices": [], "usage": {"completion_tokens": 13}}))
            api.chunk_size = 3
        else:
            api.body = completion(None, finish="length", reasoning_content="second attempt")
        with pytest.raises(client.ApiError) as error:
            run_node(profile.id, **args)
        assert error.value.code == "unfinished"
        assert sent[-1]["text"] == "second attempt" and sent[-1]["status"] == "limit"
        assert sent[-1]["node"] == "12:7" and sent[-1]["tokens"] == 13
        assert sent[-1]["model"] == profile.model
        assert "private partial" not in repr(sent)
        assert "second attempt" not in str(error.value) + repr(messages) + repr(memory.recall("12:7"))
        assert run_node(profile.id, **args, repeat_last=True)[0] == "Good prompt"
        assert len(sent) == len(api.calls) == 2


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("field", ["content", "reasoning_content"])
@pytest.mark.parametrize("finish", ["stop", "length"])
def test_no_credential_echo_even_when_response_is_cut_short(sent, stream, field, finish):
    with fake_server() as api:
        profile = local_profile(api, stream=stream, secret=profiles.SecretRef("vault", "dummy"))
        if stream:
            offer(api, events(chunk(reasoning_content="sample"), chunk(**{field: SECRET[:8]}),
                              chunk(**{field: SECRET[8:]}), chunk("final", finish=finish)))
        else:
            api.body = completion(SECRET if field == "content" else "final", finish=finish,
                                  reasoning_content=SECRET if field != "content" else "sample")
        with pytest.raises(client.ApiError):
            with reasoning.capture("9", "writer", "model"):
                http_client(profile, authorize=lambda _: SECRET).complete(job(profile))
    assert sent[0]["text"] == "" and SECRET not in json.dumps(sent)


@pytest.mark.parametrize("end,expected", [
    ([], "partial"),
    ([chunk(finish="content_filter")], ""),
    ([chunk(tool_calls=[{"id": "call"}])], ""),
    ([b"malformed"], ""),
])
def test_only_valid_stream_fragments_can_be_seen(sent, end, expected):
    with fake_server() as api:
        offer(api, events(chunk(reasoning_content="partial"), *end, done=False))
        with pytest.raises(client.ApiError):
            with reasoning.capture("9", "writer", "model"):
                http_client(local_profile(api)).complete(job())
    assert sent[0]["text"] == expected and sent[0]["status"] == "failed"


def test_cancelled_api_capture_keeps_received_text_and_no_tasks(sent):
    async def cancel(api):
        profile = local_profile(api)
        offer(api, events(*(chunk(reasoning_content="word ") for _ in range(1000)), done=False))
        api.chunk_delay, api.chunk_size = 0.01, 128
        connection = http_client(profile)
        with pytest.raises(asyncio.CancelledError):
            with reasoning.capture("8", "writer", profile.model):
                task = asyncio.create_task(connection.complete_async(job(profile)))
                for _ in range(300):
                    if api.calls or task.done():
                        break
                    await asyncio.sleep(.01)
                await asyncio.sleep(.1)
                task.cancel()
                await task
        assert sent[0]["status"] == "interrupted" and sent[0]["text"].startswith("word ")
        assert asyncio.all_tasks() == {asyncio.current_task()}

    with fake_server() as api:
        asyncio.run(cancel(api))


def test_failed_repair_visible_even_when_writer_returns_first_answer(sent, node_environment, monkeypatch):
    directory, _ = node_environment
    first = ANSWER.replace("[Shot 1]", "[Shot 3]")
    attempts = iter((completion(first, reasoning_content="first"),
                     completion("", finish="length", reasoning_content="repair")))

    async def exchange(*args, **kwargs):
        return next(attempts)

    with fake_server() as api:
        profile = local_profile(api)
        config.save_profiles(profiles.ProfileSet((profile,)), directory)
        monkeypatch.setattr(client, "_exchange", exchange)
        output = run_node(profile.id, "T2VA", "test", "16:9", 5, system_prompt="test guide",
                          unique_id="42", repair_once=True)
    assert output[0] == first and output[-4] == "first"
    assert len(sent) == 1 and sent[0]["text"] == "repair" and sent[0]["status"] == "limit"


def test_preview_delivery_error_cannot_change_generation_failure(monkeypatch):
    def offline(*_):
        raise OSError("Socket closed")

    monkeypatch.setattr(reasoning, "_recipient", lambda: (SimpleNamespace(send_sync=offline), "sid"))
    with pytest.raises(RuntimeError, match="generation stopped"):
        with reasoning.capture("9", "writer", "model"):
            raise RuntimeError("generation stopped")
    assert reasoning.current() is None


def test_no_socket_never_falls_back_to_broadcast(monkeypatch):
    out = []
    server = SimpleNamespace(send_sync=lambda *args: out.append(args), client_id="different-client")
    monkeypatch.setitem(sys.modules, "server", SimpleNamespace(PromptServer=SimpleNamespace(instance=server)))
    monkeypatch.setitem(sys.modules, "comfy_execution.progress",
                        SimpleNamespace(get_progress_state=lambda: SimpleNamespace(client_id=None)))
    with reasoning.capture("9", "writer", "model") as trace:
        trace.update("sample")
    assert out == []


def test_context_isolated_and_bounded(sent, monkeypatch):
    monkeypatch.setattr(reasoning, "MAX_CHARS", 4)

    async def one(node):
        with reasoning.capture(node, "writer", "model"):
            await asyncio.sleep(0)
            await asyncio.to_thread(lambda: reasoning.current().update("prefix" + node))

    async def run():
        await asyncio.gather(one("1234"), one("9876"))

    asyncio.run(run())
    assert len(sent) == 2 and all(r["truncated"] and r["node"] == r["text"] for r in sent)
