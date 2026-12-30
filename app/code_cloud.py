"""Where `samantha code` finds a model that can use tools, and how it talks to one: a streamed chat in OpenAI's shape.

Her own models run on this computer (app/tools_llm.py). One too small for them (app/ram_guard.py says no under 16 GB) can
use a big hosted model instead: cloud/worker.js, a Worker on your own Cloudflare account. It is off until the file
~/.samantha/cloud.json names its address and key, and that file is the only thing that turns it on. With it on, what you
type, the folder's path and file names, its CLAUDE.md, the files she reads and the output of the commands she runs go to that Worker;
the first screen says so and names the model, which is not her own.

    python3 app/code_cloud.py --setup URL    # the key comes on standard input; both are kept in ~/.samantha/cloud.json
    python3 app/code_cloud.py                # self-check, no network
"""
import http.client
import json
import os
import sys
import urllib.error
import urllib.request

FILE = os.environ.get("SAMANTHA_CLOUD_FILE") or os.path.join(os.path.expanduser("~"), ".samantha", "cloud.json")
NAMES = {"big": "GLM 5.3", "quick": "DeepSeek V4.1 Flash"}  # cloud/rules.js MODELS, as people know them
TIMEOUT = 300


class CloudError(Exception):
    """Why the model did not answer, in words for the person at the terminal."""


def settings(path=None):
    """{"url", "key"} from the file, or None when the cloud is off or the file is not usable. Only https, or this computer."""
    try:
        with open(path or FILE) as f:
            got = json.load(f)
        url, key = str(got["url"]).rstrip("/"), str(got["key"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    local = url.startswith(("http://127.0.0.1:", "http://localhost:"))
    return {"url": url, "key": key} if key and (url.startswith("https://") or local) else None


def setup(url, key, path=None):
    """Keep the address and key in the file, readable by you alone. Raises ValueError when they would not be used."""
    path = path or FILE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"url": url.strip().rstrip("/"), "key": key.strip()}, f)
    os.chmod(path, 0o600)
    if not settings(path):
        os.remove(path)
        raise ValueError("That needs an https address and a key.")


def of(value, kind):
    """value when it is the kind it should be, else an empty one: what comes over the network may be anything."""
    return value if isinstance(value, kind) else kind()


def read_stream(lines, on_text=None, on_think=None):
    """A streamed answer added up: {"content", "tool_calls": [{"id", "name", "arguments"}], "usage", "cut"}. lines are the
    stream's own, bytes or text. cut says the length limit ended it. on_text gets each piece of the answer as it comes, on_think each piece of reasoning."""
    content, calls, usage, cut = [], {}, {}, False
    for raw in lines:
        line = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
        if not line.startswith("data: {"):
            continue
        try:
            piece = json.loads(line[6:])
        except (ValueError, RecursionError):
            continue
        if piece.get("error"):
            raise CloudError(str(of(piece["error"], dict).get("message") or "The model stopped with an error."))
        seen = {k: v for k, v in of(piece.get("usage"), dict).items() if isinstance(v, int)}
        if seen.get("total_tokens", 0) >= usage.get("total_tokens", 0):
            usage = seen  # each piece counts itself; the last line counts everything
        for choice in of(piece.get("choices"), list):
            choice = of(choice, dict)
            delta, cut = of(choice.get("delta"), dict), cut or choice.get("finish_reason") == "length"
            delta = {k: v for k, v in delta.items() if isinstance(v, list if k == "tool_calls" else str)}
            if delta.get("content"):
                content.append(delta["content"])
                if on_text:
                    on_text(delta["content"])
            elif on_think and (delta.get("reasoning_content") or delta.get("reasoning")):
                on_think(delta.get("reasoning_content") or delta.get("reasoning"))
            for call in delta.get("tool_calls") or []:
                call = of(call, dict)
                slot = calls.setdefault(of(call.get("index"), int), {"id": "", "name": "", "arguments": ""})
                fn = of(call.get("function"), dict)
                slot["id"] = of(call.get("id"), str) or slot["id"]
                slot["name"] += of(fn.get("name"), str)
                slot["arguments"] += of(fn.get("arguments"), str)
    made = [dict(c, id=c["id"] or f"call_{i}") for i, c in sorted(calls.items()) if c["name"]]
    return {"content": "".join(content), "tool_calls": made, "usage": usage, "cut": cut}


def chat(where, model, messages, tools=None, on_text=None, on_think=None, opener=None, effort=None):
    """One streamed turn from the model at where ({"url", "key"}). opener(request) stands in for the network in tests.
    effort ("low", "medium", "high") says how long to think.     Raises CloudError, never anything else, when there is no answer."""
    body = {"model": model, "messages": messages, "stream": True, "stream_options": {"include_usage": True}}
    if tools:
        body["tools"] = tools
    if effort:
        body["reasoning_effort"] = effort
    req = urllib.request.Request(where["url"] + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer " + where.get("key", ""),
                                  "User-Agent": "samantha-code"})
    try:
        with (opener or (lambda r: urllib.request.urlopen(r, timeout=TIMEOUT)))(req) as answer:
            return read_stream(answer, on_text, on_think)
    except urllib.error.HTTPError as e:
        try:
            said = json.load(e)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            said = f"The model's server answered {e.code}."
        raise CloudError(said) from None
    except (OSError, ValueError, http.client.HTTPException) as e:  # the last is a stream cut part way (IncompleteRead)
        raise CloudError(f"The model did not answer ({e}). Check the network and try again.") from None


def spent(where, opener=None):
    """(dollars used today, the day's cap) as the Worker counts them, or None when it does not say."""
    req = urllib.request.Request(where["url"] + "/v1/models", headers={"Authorization": "Bearer " + where.get("key", ""), "User-Agent": "samantha-code"})
    try:
        with (opener or (lambda r: urllib.request.urlopen(r, timeout=5)))(req) as answer:
            got = json.load(answer)
        return float(got["used"]), float(got["cap"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def check():
    """The file, and a stream read back, with nothing sent anywhere."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "s", "cloud.json")
        assert settings(path) is None
        setup("https://x.example/ ", " k1\n", path)
        assert settings(path) == {"url": "https://x.example", "key": "k1"} and oct(os.stat(path).st_mode)[-3:] == "600"
        for bad in ("http://x.example", "ftp://x"):
            try:
                setup(bad, "k", path)
                raise AssertionError(bad)
            except ValueError:
                assert not os.path.exists(path)
        setup("http://127.0.0.1:8798", "k", path)
        assert settings(path)["url"] == "http://127.0.0.1:8798"
    said, thought = [], []
    lines = [b'data: {"choices":[{"delta":{"role":"assistant","content":""}}],"usage":{"total_tokens":9}}\n', b"\n",
             'data: {"choices":[{"delta":{"reasoning_content":"hm"}}]}', 'data: {"choices":[{"delta":{"content":"On "}}]}',
             'data: {"choices":[{"delta":{"content":"it."}}]}', "data: not json",
             'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"c1","function":{"name":"run"}}]}}]}',
             'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"{\\"command\\":"}}]}}]}',
             'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"\\"ls\\"}"}},{"index":1,"function":{"name":"read_file","arguments":"{}"}}]}}]}',
             'data: {"response":"","usage":{"prompt_tokens":7,"completion_tokens":5,"total_tokens":12}}', "data: [DONE]"]
    got = read_stream(lines, said.append, thought.append)
    assert got["content"] == "On it." and said == ["On ", "it."] and thought == ["hm"], got
    assert got["tool_calls"] == [{"id": "c1", "name": "run", "arguments": '{"command":"ls"}'}, {"id": "call_1", "name": "read_file", "arguments": "{}"}], got
    assert got["usage"]["total_tokens"] == 12
    for odd in ('{"choices":[{"delta":null}]}', '{"choices":[null]}', '{"choices":{"a":1}}', '{"usage":5}', '{"usage":{"total_tokens":"x"}}', '{"choices":[{"delta":{"content":5}}]}',
                '{"choices":[{"delta":{"tool_calls":[null,{"function":null,"index":"a"},{"function":{"name":5}}]}}]}'):
        assert read_stream(["data: " + odd])["content"] == "" and read_stream(["data: " + odd])["tool_calls"] == [], odd  # a wrong shape is skipped
    try:
        read_stream(['data: {"error":{"message":"Today is spent."}}'])
        raise AssertionError("no error")
    except CloudError as e:
        assert str(e) == "Today is spent."

    def down(request):
        """A network that is not there."""
        raise OSError("no route")
    try:
        chat({"url": "https://x.example", "key": "k"}, "big", [], opener=down)
        raise AssertionError("no error")
    except CloudError as e:
        assert "did not answer" in str(e)
    assert spent({"url": "https://x.example", "key": "k"}, opener=down) is None

    class Halved:
        """An answer whose stream is cut in the middle of a piece."""

        def __enter__(self):
            """Open, as urlopen's answer does."""
            return self

        def __exit__(self, *args):
            """Close, and let the error through."""
            return False

        def __iter__(self):
            """One good line, then the cut."""
            yield b'data: {"choices":[{"delta":{"content":"On "}}]}\n'
            raise http.client.IncompleteRead(b"da")
    try:
        chat({"url": "https://x.example", "key": "k"}, "big", [], opener=lambda request: Halved())
        raise AssertionError("no error")
    except CloudError as e:
        assert "did not answer" in str(e)
    print("code_cloud ok")


if __name__ == "__main__":
    if "--setup" in sys.argv:
        setup(sys.argv[sys.argv.index("--setup") + 1], sys.stdin.readline())
        print(f"Kept in {FILE}. `samantha code` now uses the hosted model; delete the file to turn it off.")
    else:
        check()
