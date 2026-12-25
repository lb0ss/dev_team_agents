import io
import sys

import pytest

from dev_team_agents import main


@pytest.fixture
def fake_run(clean_env, monkeypatch, tmp_path):
    """Run main.run() with the sandbox and the crew replaced; returns what kickoff received."""
    monkeypatch.chdir(tmp_path)
    calls = {}

    class FakeCrew:
        def kickoff(self, inputs):
            calls["inputs"] = inputs

    class FakeTeam:
        def crew(self):
            return FakeCrew()

    monkeypatch.setattr(main, "start_sandbox", lambda: calls.setdefault("sandbox", True))
    monkeypatch.setattr(main, "DevTeam", FakeTeam)

    def run(*argv, stdin=""):
        monkeypatch.setattr(sys, "argv", ["run_crew", *argv])
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        main.run()
        return calls

    return run


def test_requirements_from_file(fake_run, tmp_path):
    spec = tmp_path / "spec.md"
    spec.write_text("Build a to-do app.\n")
    assert fake_run(str(spec))["inputs"] == {"requirements": "Build a to-do app."}


def test_requirements_as_text_with_model_flag(fake_run, monkeypatch):
    calls = fake_run("A", "to-do", "app", "--model", "openai/gpt-5.5")
    assert calls["inputs"]["requirements"] == "A to-do app"
    assert main.os.environ["MODEL"] == "openai/gpt-5.5"


def test_requirements_piped_keep_blank_lines(fake_run, capsys):
    calls = fake_run(stdin="line one\n\nline three\n")
    assert calls["inputs"]["requirements"] == "line one\n\nline three"
    assert "(3 lines)" in capsys.readouterr().out


def test_empty_requirements_stop_before_the_sandbox(fake_run):
    with pytest.raises(SystemExit, match="No requirements given"):
        fake_run(stdin="   \n")


def test_bad_profile_stops_before_reading_requirements(fake_run):
    with pytest.raises(SystemExit, match="No model profile 'nope'"):
        fake_run("--models", "nope", stdin="never read")


def test_missing_key_stops_before_the_sandbox(fake_run, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY"):
        fake_run("x")
