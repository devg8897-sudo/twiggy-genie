import unittest
from types import SimpleNamespace
from unittest.mock import patch

from google.genai import types

from twiggy import agent


class AgentTests(unittest.TestCase):
    def test_model_cannot_place_order(self):
        call = SimpleNamespace(name="place_order", args={}, id="1")
        content = types.Content(role="model", parts=[types.Part(text="x")])
        replies = iter([
            SimpleNamespace(function_calls=[call], text=None,
                            candidates=[SimpleNamespace(content=content)]),
            SimpleNamespace(function_calls=None, text="Press Confirm",
                            candidates=[SimpleNamespace(content=content)])])
        llm = SimpleNamespace(models=SimpleNamespace(
            generate_content=lambda **kwargs: next(replies)))
        with patch.object(agent, "declarations", lambda token: []), \
                patch.object(agent, "call_tool") as tool:
            out = agent.chat(99, "token", "order it now", llm=llm)
        tool.assert_not_called()
        self.assertFalse(out["trace"][0]["ok"])
