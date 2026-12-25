from types import SimpleNamespace

from crewai.utilities.agent_utils import is_tool_call_list

from dev_team_agents import patch  # noqa: F401
from crewai.llms.providers.openai.completion import OpenAICompletion


def test_responses_tool_calls_are_recognized_by_the_agent_loop():
    response = SimpleNamespace(output=[
        SimpleNamespace(type="reasoning"),
        SimpleNamespace(type="function_call", call_id="call_1", name="list_files", arguments='{"path": "."}'),
    ])
    calls = OpenAICompletion._extract_function_calls_from_response(None, response)
    assert is_tool_call_list(calls)
    assert calls[0]["function"] == {"name": "list_files", "arguments": '{"path": "."}'}


def test_tool_messages_become_responses_items():
    assistant = {"role": "assistant", "content": None, "tool_calls": [
        {"id": "call_1", "type": "function", "function": {"name": "read_file", "arguments": {"path": "a.txt"}}}]}
    tool = {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": "hello"}
    user = {"role": "user", "content": "hi"}
    assert patch._to_responses_items(assistant) == [
        {"type": "function_call", "call_id": "call_1", "name": "read_file", "arguments": '{"path": "a.txt"}'}]
    assert patch._to_responses_items(tool) == [{"type": "function_call_output", "call_id": "call_1", "output": "hello"}]
    assert patch._to_responses_items(user) == [user]
