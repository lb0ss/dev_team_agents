"""The crew is built the way the design says: agents, tools, models, task order and context. No model is called."""
import pytest

from dev_team_agents.crew import CONTEXT7, DevTeam

TOOLS = {
    "product_manager": set(),
    "ui_ux_designer": {"list_files", "read_file", "write_file", "edit_file"},
    "tech_lead": {"list_files", "read_file"},
    "backend_engineer": {"list_files", "read_file", "write_file", "edit_file", "run_command"},
    "frontend_engineer": {"list_files", "read_file", "write_file", "edit_file", "run_command"},
    "test_engineer": {"list_files", "read_file", "write_file", "edit_file", "run_command"},
}
USES_CONTEXT7 = {"tech_lead", "backend_engineer", "frontend_engineer"}
TASKS = [
    ("prd_task", "product_manager", [], "sandbox/docs/prd.md"),
    ("mockup_task", "ui_ux_designer", ["prd_task"], "sandbox/design/design-notes.md"),
    ("tech_design_task", "tech_lead", ["prd_task", "mockup_task"], "sandbox/docs/design.md"),
    ("backend_task", "backend_engineer", ["prd_task", "tech_design_task"], None),
    ("frontend_task", "frontend_engineer", ["prd_task", "mockup_task", "tech_design_task"], None),
    ("test_task", "test_engineer", ["prd_task", "tech_design_task", "backend_task", "frontend_task"],
     "sandbox/docs/test-report.md"),
]


def build():
    team = DevTeam()
    return team, team.crew()


def key(agent):
    return agent.role.strip()


@pytest.fixture
def crew(clean_env):
    return build()


def test_six_agents_with_their_tools_and_mcps(crew):
    team, c = crew
    assert len(c.agents) == 6
    for name, tools in TOOLS.items():
        agent = getattr(team, name)()
        assert {t.name for t in agent.tools} == tools, name
        assert (agent.mcps == CONTEXT7) == (name in USES_CONTEXT7), name


def test_sequential_task_order_agents_context_and_outputs(crew):
    team, c = crew
    assert c.process.value == "sequential"
    by_desc = {t.description: name for name, *_ in TASKS for t in [getattr(team, name)()]}
    assert [by_desc[t.description] for t in c.tasks] == [name for name, *_ in TASKS]
    for task, (name, agent_name, context, output) in zip(c.tasks, TASKS):
        assert key(task.agent) == key(getattr(team, agent_name)()), name
        assert [by_desc[t.description] for t in (task.context if isinstance(task.context, list) else [])] == context, name
        assert task.output_file == output, name


def test_only_input_is_requirements(crew):
    _, c = crew
    import re
    names = set()
    for t in c.tasks:
        names |= set(re.findall(r"\{(\w+)\}", t.description + t.expected_output))
    for a in c.agents:
        names |= set(re.findall(r"\{(\w+)\}", a.role + a.goal + a.backstory))
    assert names == {"requirements"}


@pytest.mark.parametrize("value, expected", [(None, True), ("on", True), ("off", False), ("0", False), ("No", False)])
def test_approvals_pause_only_prd_and_mockups(clean_env, monkeypatch, value, expected):
    if value is not None:
        monkeypatch.setenv("APPROVALS", value)
    _, c = build()
    assert [t.human_input for t in c.tasks] == [expected, expected, False, False, False, False]


def test_default_models_and_profile(clean_env, monkeypatch):
    _, c = build()
    models = [a.llm.model for a in c.agents]
    assert models[:5] == ["claude-opus-5-5"] * 5
    assert models[5] == "gpt-5.5"
    monkeypatch.setenv("MODEL", "openai/gpt-5.5")
    _, c = build()
    assert {a.llm.model for a in c.agents} == {"gpt-5.5"}
