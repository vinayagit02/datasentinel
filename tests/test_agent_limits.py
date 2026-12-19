from types import SimpleNamespace as NS
import datasentinel_core.agent as agent

class FakeClient:
    """Always asks for a tool, so the agent would loop forever."""
    def __init__(self, tool="list_tables", args="{}", tokens=1000):
        self.tool, self.args, self.tokens = tool, args, tokens
        self.chat = NS(completions=NS(create=self.create))
    def create(self, **kw):
        call = NS(id="c1", function=NS(name=self.tool, arguments=self.args))
        msg = {"role": "assistant", "content": None}
        msg = NS(**msg, tool_calls=[call])
        return NS(choices=[NS(message=msg)],
                  usage=NS(prompt_tokens=self.tokens, completion_tokens=0))

def fake_append_safe(monkeypatch, client):
    monkeypatch.setattr(agent, "client", client)

def test_step_limit(monkeypatch):
    fake_append_safe(monkeypatch, FakeClient())
    assert "too many steps" in agent.run_agent("x", max_steps=3)

def test_cost_limit(monkeypatch):
    fake_append_safe(monkeypatch, FakeClient(tokens=10_000_000))
    assert "cost limit" in agent.run_agent("x", max_cost=0.01)

def test_unknown_tool_does_not_crash(monkeypatch):
    fake_append_safe(monkeypatch, FakeClient(tool="drop_table"))
    assert "too many steps" in agent.run_agent("x", max_steps=2)

def test_bad_json_does_not_crash(monkeypatch):
    fake_append_safe(monkeypatch, FakeClient(args="{not json"))
    assert "too many steps" in agent.run_agent("x", max_steps=2)