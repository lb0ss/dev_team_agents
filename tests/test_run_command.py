"""run_command against a real container. Skipped when Docker is not running."""
import subprocess

import pytest

from dev_team_agents.tools import sandbox_tools as st

run_command = st.run_command.func


def docker_running() -> bool:
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=20).returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


pytestmark = [pytest.mark.docker, pytest.mark.skipif(not docker_running(), reason="Docker is not running")]


@pytest.fixture(scope="module")
def container(tmp_path_factory):
    """A separate test container and folder, so a real crew run's sandbox is never touched."""
    mp = pytest.MonkeyPatch()
    root = tmp_path_factory.mktemp("docker") / "sandbox"
    mp.setattr(st, "SANDBOX_DIR", root)
    mp.setattr(st, "CONTAINER", "dev-team-agents-sandbox-test")
    mp.setattr(st, "APP_PORT", "18765")
    st.start_sandbox()
    yield root
    st.stop_sandbox()
    mp.undo()


def test_toolchain_is_installed(container):
    result = run_command("node --version && npm --version && uv --version")
    assert result.startswith("Exit code: 0")
    assert "v22." in result and "uv " in result


def test_stderr_and_exit_code_are_reported(container):
    result = run_command("echo out; echo err >&2; exit 3")
    assert result.startswith("Exit code: 3")
    assert "out" in result and "err" in result


def test_workdir_and_files_are_shared_with_the_host(container):
    (container / "backend").mkdir()
    assert "/workspace/backend" in run_command("pwd", workdir="backend")
    run_command("echo hi > made.txt", workdir="backend")
    assert (container / "backend/made.txt").read_text() == "hi\n"


def test_workdir_outside_the_sandbox_is_refused(container):
    assert "outside the sandbox" in run_command("ls", workdir="..")
    assert "No such folder" in run_command("ls", workdir="nope")


def test_state_persists_between_commands(container):
    run_command("export X=1; touch /tmp/marker")
    assert run_command("ls /tmp/marker").startswith("Exit code: 0")


def test_timeout_stops_the_command(container):
    result = run_command("sleep 30", timeout_seconds=2)
    assert "Exit code: 124" in result and "stopped after 2 seconds" in result


def test_missing_container_message(container, monkeypatch):
    monkeypatch.setattr(st, "CONTAINER", "dev-team-agents-no-such-container")
    assert "not running" in run_command("true")
