import pytest

from dev_team_agents.tools import sandbox_tools as st

FAKE_KEYS = {"ANTHROPIC_API_KEY": "test", "OPENAI_API_KEY": "test", "OPENROUTER_API_KEY": "test"}


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """Point the sandbox tools at an empty temporary folder."""
    root = tmp_path / "sandbox"
    root.mkdir()
    monkeypatch.setattr(st, "SANDBOX_DIR", root)
    return root


@pytest.fixture
def clean_env(monkeypatch):
    """No model overrides, approvals on, and fake keys so no real key is ever used."""
    for name in ("MODEL", "MODELS", "APPROVALS"):
        monkeypatch.delenv(name, raising=False)
    for name, value in FAKE_KEYS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("CREWAI_TRACING_ENABLED", "false")
    monkeypatch.setenv("CREWAI_DISABLE_TELEMETRY", "true")
    monkeypatch.setenv("OTEL_SDK_DISABLED", "true")
