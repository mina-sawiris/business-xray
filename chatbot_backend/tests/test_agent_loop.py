import json
import types
import unittest

from app.agent import FALLBACK_ANSWER, run_agent
from app.errors import ToolError


def tool_call(call_id, name, args):
    return types.SimpleNamespace(
        id=call_id, function=types.SimpleNamespace(name=name, arguments=args if isinstance(args, str) else json.dumps(args)))


def message(content=None, calls=None):
    return types.SimpleNamespace(content=content, tool_calls=calls)


class FakeClient:
    """Returns scripted messages and records every request."""

    def __init__(self, script):
        self.script = list(script)
        self.requests = []
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        msg = self.script.pop(0)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])


def run(client, registry, max_steps=6, history=None):
    return run_agent(client, model="m", system_prompt="SYS", history=history or [], user_message="q",
                     registry=registry, schemas=[{"type": "function"}], max_steps=max_steps)


class AgentLoopTests(unittest.TestCase):
    def test_direct_answer_without_tools(self):
        res = run(FakeClient([message("hello")]), {})
        self.assertEqual((res.answer, res.tool_calls, res.steps), ("hello", [], 1))

    def test_tool_round_trip_and_message_order(self):
        client = FakeClient([message(None, [tool_call("c1", "add", {"a": 1, "b": 2})]), message("sum is 3")])
        res = run(client, {"add": lambda a, b: {"sum": a + b}}, history=[{"role": "user", "content": "earlier"}])
        self.assertEqual(res.answer, "sum is 3")
        self.assertEqual(res.tool_calls[0]["name"], "add")
        self.assertTrue(res.tool_calls[0]["ok"])
        second = client.requests[1]["messages"]
        self.assertEqual([m["role"] for m in second], ["system", "user", "user", "assistant", "tool"])
        self.assertEqual(second[3]["tool_calls"][0]["id"], "c1")
        self.assertEqual(second[4]["tool_call_id"], "c1")
        self.assertEqual(json.loads(second[4]["content"]), {"sum": 3})
        self.assertNotIn("temperature", client.requests[0])

    def test_unknown_tool_bad_json_and_bad_args_are_reported_to_the_model(self):
        calls = [tool_call("1", "nope", {}), tool_call("2", "add", "{not json"), tool_call("3", "add", {"zzz": 1})]
        client = FakeClient([message(None, calls), message("done")])
        res = run(client, {"add": lambda a, b: a + b})
        self.assertEqual([c["ok"] for c in res.tool_calls], [False, False, False])
        tool_msgs = [m for m in client.requests[1]["messages"] if m["role"] == "tool"]
        self.assertEqual(len(tool_msgs), 3)
        self.assertIn("Unknown tool", tool_msgs[0]["content"])
        self.assertIn("valid JSON", tool_msgs[1]["content"])
        self.assertIn("Invalid arguments", tool_msgs[2]["content"])

    def test_tool_error_message_is_visible_but_internal_errors_are_hidden(self):
        def user_error():
            raise ToolError("category not found")

        def crash():
            raise RuntimeError("password=secret host=db.internal")

        client = FakeClient([message(None, [tool_call("1", "u", {}), tool_call("2", "c", {})]), message("ok")])
        run(client, {"u": user_error, "c": crash})
        contents = [m["content"] for m in client.requests[1]["messages"] if m["role"] == "tool"]
        self.assertIn("category not found", contents[0])
        self.assertNotIn("secret", contents[1])
        self.assertNotIn("db.internal", contents[1])

    def test_step_cap_forces_final_answer_without_tools(self):
        endless = [message(None, [tool_call(str(i), "t", {})]) for i in range(3)]
        client = FakeClient(endless + [message("best effort answer")])
        res = run(client, {"t": lambda: {"ok": True}}, max_steps=3)
        self.assertEqual(res.answer, "best effort answer")
        self.assertEqual(len(res.tool_calls), 3)
        self.assertEqual(client.requests[-1]["tool_choice"], "none")
        self.assertIn("Tool budget", client.requests[-1]["messages"][-1]["content"])

    def test_empty_model_answer_falls_back(self):
        self.assertEqual(run(FakeClient([message("   ")]), {}).answer, FALLBACK_ANSWER)

    def test_huge_tool_output_is_truncated(self):
        client = FakeClient([message(None, [tool_call("1", "big", {})]), message("ok")])
        run(client, {"big": lambda: {"x": "a" * 50000}})
        content = [m for m in client.requests[1]["messages"] if m["role"] == "tool"][0]["content"]
        self.assertLess(len(content), 13000)
        self.assertTrue(content.endswith("[truncated]"))


if __name__ == "__main__":
    unittest.main()
