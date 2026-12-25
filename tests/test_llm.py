import pytest

from dev_team_agents import llm


def test_route_for_known_prefixes():
    assert llm.route_for("anthropic/claude-opus-5-5").key_env == "ANTHROPIC_API_KEY"
    assert llm.route_for("openai/gpt-5.5").key_env == "OPENAI_API_KEY"
    assert llm.route_for("openrouter/anthropic/claude-opus-5-5").key_env == "OPENROUTER_API_KEY"
    assert llm.route_for("ollama/qwen3-coder").key_env is None


@pytest.mark.parametrize("model", ["gpt-5", "mistral/large", "anthropic"])
def test_route_for_unknown_model(model):
    with pytest.raises(ValueError, match="Unsupported model"):
        llm.route_for(model)


def test_make_llm_route_settings(clean_env):
    assert llm.make_llm("anthropic/claude-opus-5-5").max_tokens == 16000
    assert llm.make_llm("openai/gpt-5.5").api == "responses"
    assert llm.make_llm("openrouter/anthropic/claude-opus-5-5").max_tokens == 16000


DEFAULTS = {"product_manager": "anthropic/a", "test_engineer": "openai/b"}


def test_choose_models_defaults(clean_env):
    assert llm.choose_models(DEFAULTS) == DEFAULTS


def test_model_beats_profile(clean_env, monkeypatch):
    monkeypatch.setenv("MODELS", "cheaper")
    monkeypatch.setenv("MODEL", "openai/x")
    assert llm.choose_models(DEFAULTS) == {"product_manager": "openai/x", "test_engineer": "openai/x"}


def test_profile_overrides_only_what_it_names(clean_env, monkeypatch, tmp_path):
    (tmp_path / "mine.yaml").write_text("test_engineer: anthropic/c\n")
    monkeypatch.setattr(llm, "PROFILES_DIR", tmp_path)
    monkeypatch.setenv("MODELS", "mine")
    assert llm.choose_models(DEFAULTS) == {"product_manager": "anthropic/a", "test_engineer": "anthropic/c"}


def test_unknown_profile_and_unknown_agent(clean_env, monkeypatch, tmp_path):
    monkeypatch.setenv("MODELS", "nope")
    with pytest.raises(ValueError, match="No model profile 'nope'. Available: best, cheaper"):
        llm.choose_models(DEFAULTS)
    (tmp_path / "typo.yaml").write_text("tester: anthropic/c\n")
    monkeypatch.setattr(llm, "PROFILES_DIR", tmp_path)
    monkeypatch.setenv("MODELS", "typo")
    with pytest.raises(ValueError, match="unknown agents: tester"):
        llm.choose_models(DEFAULTS)


@pytest.mark.parametrize("profile", ["best", "cheaper"])
def test_shipped_profiles_name_every_agent_with_valid_models(clean_env, monkeypatch, profile):
    monkeypatch.setenv("MODELS", profile)
    models = llm.models_for_run()
    assert set(models) == set(llm.load_profile(profile))
    for model in models.values():
        llm.route_for(model)


def test_check_keys(clean_env, monkeypatch):
    llm.check_keys({"a": "anthropic/x", "b": "ollama/y"})
    monkeypatch.delenv("OPENROUTER_API_KEY")
    with pytest.raises(SystemExit, match="OPENROUTER_API_KEY"):
        llm.check_keys({"a": "openrouter/x"})


def test_describe_mentions_ollama_context_only_when_used():
    assert "OLLAMA_CONTEXT_LENGTH" not in llm.describe({"a": "anthropic/x"})
    text = llm.describe({"a": "ollama/qwen3-coder"})
    assert "Ollama (local)" in text and "OLLAMA_CONTEXT_LENGTH" in text
