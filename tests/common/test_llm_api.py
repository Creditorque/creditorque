import io
import json

from common import llm_api


def test_decide_parses_probability_caches_and_skips_cached(monkeypatch, tmp_path):
    monkeypatch.setenv("CREDIT_LAB_DATA", str(tmp_path))
    sent = []

    def fake_urlopen(req, timeout):
        body = json.loads(req.data)
        sent.append(body)
        assert body["questions"]["q"]["type"] == "noul"
        p = 0.8 if "redeem" in body["state"] else 0.1
        return io.BytesIO(
            json.dumps(
                {
                    "model": "m",
                    "answers": {"q": {"type": "noul", "noul": p}},
                    "usage": {"input_tokens": 5, "output_tokens": 0},
                }
            ).encode()
        )

    monkeypatch.setattr(llm_api.urllib.request, "urlopen", fake_urlopen)
    items = [("a", "we will redeem the notes"), ("b", "quarterly results")]
    res = llm_api.decide("t", "1", "Is it a redemption?", {"true": "yes", "false": "no"}, items)
    assert [r.output["p_yes"] for r in res] == [0.8, 0.1] and len(sent) == 2
    again = llm_api.decide("t", "1", "Is it a redemption?", {"true": "yes", "false": "no"}, items)
    assert [r.output for r in again] == [r.output for r in res] and len(sent) == 2


def test_cli_call_does_not_inherit_the_api_key(monkeypatch):
    from common import llm

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")
    seen = {}

    class P:
        returncode, stdout, stderr = 0, "{}", ""

    def fake_run(cmd, **kw):
        seen.update(kw["env"])
        return P()

    monkeypatch.setattr(llm.subprocess, "run", fake_run)
    llm._run_cli("s", "p", {}, "sonnet")
    assert "ANTHROPIC_API_KEY" not in seen and "PATH" in seen


def test_batch_resumes_a_pending_batch_instead_of_paying_twice(monkeypatch, tmp_path):
    from types import SimpleNamespace as NS

    import anthropic

    monkeypatch.setenv("CREDIT_LAB_DATA", str(tmp_path))
    monkeypatch.setattr(llm_api, "POLL_S", 0)
    created, polls = [], {"n": 0}

    class Batches:
        def create(self, requests):
            created.append(len(requests))
            self.reqs = requests
            return NS(id="b1")

        def retrieve(self, bid):
            polls["n"] += 1
            if polls["n"] == 1:
                raise KeyboardInterrupt  # the process dies while polling
            return NS(processing_status="ended")

        def results(self, bid):
            for i in ("0", "1"):
                msg = NS(
                    model="m",
                    usage=NS(input_tokens=3, output_tokens=2),
                    content=[NS(type="text", text=json.dumps({"is_event": i == "0"}))],
                )
                yield NS(custom_id=i, result=NS(type="succeeded", message=msg))

    batches = Batches()
    monkeypatch.setattr(anthropic, "Anthropic", lambda: NS(messages=NS(batches=batches)))
    items = [("a", "p0"), ("b", "p1")]
    try:
        llm_api.batch("t", "1", "s", items, {"type": "object"}, "m")
    except KeyboardInterrupt:
        pass
    res = llm_api.batch("t", "1", "s", items, {"type": "object"}, "m")
    assert created == [2] and [r.output["is_event"] for r in res] == [True, False]
    assert not list(tmp_path.rglob("*.pending.json"))
    llm_api.batch("t", "1", "s", items, {"type": "object"}, "m")  # all cached: no new batch
    assert created == [2]
