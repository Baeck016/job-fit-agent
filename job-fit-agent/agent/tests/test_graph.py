"""Tests the LangGraph wiring with a scripted fake LLM: no API key or network needed.

The fake model first asks for skill_gaps, then answers using the tool result.
"""
from unittest.mock import patch

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage

import agent


class ToolCallingFake(GenericFakeChatModel):
    """GenericFakeChatModel plus a no-op bind_tools, so the graph can bind tools to it."""

    def bind_tools(self, tools, **kwargs):
        return self


def scripted_llm():
    return ToolCallingFake(messages=iter([
        AIMessage(content="", tool_calls=[{"name": "skill_gaps", "args": {"limit": 3}, "id": "call_1"}]),
        AIMessage(content="Start with Docker: one day, and it lifts four jobs."),
    ]))


@patch("tools.requests.get")
def test_graph_calls_tool_then_answers(mock_get):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = [{"skill": "Docker", "impact": 4.0, "days": 1}]

    result = agent.build_graph(llm=scripted_llm()).invoke({"messages": [("user", "What should I learn?")]})

    assert result["messages"][-1].content == "Start with Docker: one day, and it lifts four jobs."
    tool_messages = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    assert len(tool_messages) == 1 and "Docker" in tool_messages[0].content
    assert mock_get.call_args.args[0].endswith("/gaps")
