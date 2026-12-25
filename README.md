# Dev Team Agents

A CrewAI team of six AI agents that plans, designs, builds and tests a web app from your requirements, in any stack.

You describe what you want. A Product Manager writes the PRD and a UI/UX Designer draws HTML mockups, and you approve
both. Then a Tech Lead picks the stack and writes the API contract, a Backend and a Frontend Engineer build the app
with real commands in a Docker sandbox, and a Test Engineer tests it against every acceptance criterion.

It started as an extension of the Week 3 engineering team in Ed Donner's
[agents course](https://github.com/ed-donner/agents). Compared with that crew:

- **Any stack.** Agents get Claude Code style tools (list, read, write and edit files, and run any shell command) in a
  Docker container that stays up for the whole run, instead of one tool per language.
- **Plan and design first.** Two new agents, a Product Manager and a UI/UX Designer, and two approval pauses for you.
- **Requirements at run time.** From a file, as text, or typed in the terminal, instead of hardcoded in `main.py`.
- **Model routing.** Each agent's model connects directly to Anthropic or OpenAI, or through OpenRouter or a local
  Ollama server, with the settings each provider needs. Switch models per run without editing anything.
- **Tested.** Offline tests for the tools and wiring, live tests, and a Playwright click-through of the built app.

The full design, with diagrams, is in [docs/design.md](docs/design.md).

## The team

| Agent | Produces | Default model |
|---|---|---|
| Product Manager | `docs/prd.md`: user stories with numbered acceptance criteria (you approve) | Claude Opus 5.5 |
| UI/UX Designer | `design/`: one HTML mockup per screen, plus design notes (you approve) | Claude Opus 5.5 |
| Tech Lead | `docs/design.md`: stack, layout, commands, API contract and `start.sh` | Claude Opus 5.5 |
| Backend Engineer | `backend/` and `start.sh` | Claude Opus 5.5 |
| Frontend Engineer | `frontend/`, passing its production build | Claude Opus 5.5 |
| Test Engineer | Automated tests and `docs/test-report.md`, one row per acceptance criterion | GPT-5.5 |

Everything is written to `sandbox/`, which is wiped at the start of each run.

## Requirements

- Python 3.13 and [uv](https://docs.astral.sh/uv/)
- Docker Desktop, running
- API keys for the models you use, in a `.env` file at the project root:

```bash
ANTHROPIC_API_KEY=...
OPENAI_API_KEY=...
# OPENROUTER_API_KEY=...   only if you choose openrouter/ models
```

The tech lead and engineers look up current library docs through the free [Context7](https://context7.com) MCP server,
which needs no key.

## Install

```bash
git clone https://github.com/lb0ss/dev_team_agents.git
cd dev_team_agents
uv sync
```

The first run also builds the sandbox image (`node:22-bookworm` plus uv), which takes a minute or two.

## Run

Give the requirements as a file, as text, or type them in the terminal:

```bash
uv run run_crew specs/todo-app.md                  # from a file
uv run run_crew "A habit tracker with a calendar"  # as text
uv run run_crew                                    # type them, then Ctrl-D on an empty line
```

The run prints each agent's model, checks your keys, starts the sandbox, and pauses twice:

1. After the PRD (`sandbox/docs/prd.md`).
2. After the mockups (open `sandbox/design/index.html` in a browser).

At each pause, type feedback to have the agent revise, or press Enter to approve. Set `APPROVALS=off` to skip both.

A run of the example to-do spec takes about 12 to 14 minutes. Specs work best when they name the stack, the exact
labels and button text, and the port, as in [specs/todo-app.md](specs/todo-app.md).

### Try the app it built

```bash
docker exec -it dev-team-agents-sandbox bash start.sh
```

Then open http://localhost:8000. If port 8000 was busy when the run started, the app is not published; set
`SANDBOX_PORT` (for example `SANDBOX_PORT=18000`) before the run to use another port. The container stays up until the
next run; remove it with `docker rm -f dev-team-agents-sandbox`.

## Choose models

The first of these that is set wins:

```bash
uv run run_crew specs/todo-app.md --model openai/gpt-5.5     # one model for every agent
uv run run_crew specs/todo-app.md --models cheaper           # a profile in config/models/
MODEL=anthropic/claude-sonnet-5-5 crewai run                 # crewai run takes no arguments, so use env vars
MODELS=cheaper crewai run
```

Without either, each agent uses its `llm` in `src/dev_team_agents/config/agents.yaml`.

| Prefix | Route | Key |
|---|---|---|
| `anthropic/` | Anthropic, direct | `ANTHROPIC_API_KEY` |
| `openai/` | OpenAI, direct (Responses API) | `OPENAI_API_KEY` |
| `openrouter/` | OpenRouter | `OPENROUTER_API_KEY` |
| `ollama/` | A local Ollama server | none; give it a 32K+ context, e.g. `OLLAMA_CONTEXT_LENGTH=32768 ollama serve` |

Profiles in `src/dev_team_agents/config/models/`:

- `best`: Claude Opus 5.5 for every agent.
- `cheaper`: Opus for planning and design, Claude Sonnet 5.5 for the engineers, GPT-5.5 for testing.

Add your own by creating another YAML file there; agents it leaves out keep their default.

## Test

```bash
uv run pytest                                           # offline: tools, wiring, CLI, patches (free)
LIVE=1 uv run pytest tests/test_live_agent.py           # one real agent at a time (cents)
scripts/e2e.sh specs/todo-app.md react-fastapi          # full run plus Playwright (a few dollars)
```

- The offline tests need no keys. The `run_command` tests need Docker and are skipped without it.
- `scripts/e2e.sh` reads keys from your environment, so load `.env` first (`set -a; . ./.env; set +a`). It runs the
  crew with approvals off, starts the app with `start.sh`, and runs the Playwright test in `tests/e2e/` against it.
  Each run's logs and sandbox are copied to `runs/<name>/`. Install the browser once with
  `uv run playwright install chromium`.
- The Playwright test works with any app built from `specs/todo-app.md` or `specs/todo-app-node.md`, whatever the stack.

Both example specs have passed the full end-to-end run: React + FastAPI + SQLite, and Svelte + Express + a JSON file.

## Project layout

```
src/dev_team_agents/
  main.py                  CLI: requirements input, model flags, key check, starts the sandbox and the crew
  crew.py                  the six agents and tasks, their tools and approvals
  llm.py                   model routing, profiles and key checks
  patch.py                 fixes for two CrewAI 1.14.4 bugs (see docs/design.md)
  tools/sandbox_tools.py   file tools, run_command and the Docker sandbox
  config/agents.yaml       roles, goals, backstories and default models
  config/tasks.yaml        what each agent must produce
  config/models/           model profiles
specs/                     example requirements
tests/                     offline, live and end-to-end tests
scripts/e2e.sh             full paid run plus the Playwright check
docs/design.md             the design
```

## Notes

- Built on CrewAI 1.14.4, pinned in `pyproject.toml`. `patch.py` works around two bugs in that version; re-check
  them before upgrading.
- The sandbox container has 4 GB of memory and 4 CPUs, sees only `sandbox/`, and never receives your API keys. The
  agents can still run any command inside it, including network access for package installs.
- Runs are traced to CrewAI's dashboard (`tracing=True` in `crew.py`) if you are logged in with `crewai login`.
- `scripts/sync-to-course.sh` copies the files Ed's course accepts into a local checkout of the course repo, for the
  community contribution.
