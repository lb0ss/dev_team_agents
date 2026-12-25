"""One real agent on one real task: the Product Manager writes the PRD for the to-do spec. Costs a few cents.

    LIVE=1 uv run pytest tests/test_live_agent.py -s
"""
import os
from pathlib import Path

import pytest
from crewai import Crew

from dev_team_agents.crew import DevTeam

SPEC = Path(__file__).parents[1] / "specs" / "todo-app.md"

pytestmark = [pytest.mark.live, pytest.mark.skipif(os.getenv("LIVE") != "1", reason="calls a paid model; set LIVE=1")]


def test_product_manager_writes_the_prd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # output files are written relative to the working folder
    monkeypatch.setenv("APPROVALS", "off")
    team = DevTeam()
    crew = Crew(agents=[team.product_manager()], tasks=[team.prd_task()])
    crew.kickoff(inputs={"requirements": SPEC.read_text()})

    prd = (tmp_path / "sandbox/docs/prd.md").read_text()
    assert prd.startswith("# ")
    assert "AC-1" in prd and "AC-4" in prd
    for label in ('"New task"', '"Add"', '"Delete"', "tasks left", "8000", "/api"):
        assert label in prd, label
    assert "```markdown" not in prd


def test_openai_agent_runs_its_tools_before_answering(sandbox):
    """CrewAI 1.14.4 took a Responses API tool call as the final answer; dev_team_agents.patch fixes it."""
    import uuid

    import dev_team_agents.patch  # noqa: F401
    from crewai import Agent, Task

    from dev_team_agents.llm import make_llm
    from dev_team_agents.tools.sandbox_tools import list_files, read_file

    word = f"pelican-{uuid.uuid4().hex[:8]}"
    (sandbox / "notes").mkdir()
    (sandbox / "notes/secret.txt").write_text(f"The code word is {word}.\n")
    agent = Agent(role="Clerk", goal="Answer from the files", backstory="You read files carefully.",
                  llm=make_llm("openai/gpt-5.5"), tools=[list_files, read_file], max_iter=8)
    task = Task(description="Find the code word in the sandbox files and reply with only the code word.",
                expected_output="The code word", agent=agent)
    result = Crew(agents=[agent], tasks=[task]).kickoff()
    assert word in result.raw
