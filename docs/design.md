# Dev Team Agents: design

Six CrewAI agents build an app in any stack, inside one Docker sandbox, with you approving the PRD and the mockups.
This extends the Week 3 engineering team from Ed Donner's agents course: a Product Manager and a UI/UX Designer join
the original four agents, the tools become general like Claude Code's, and an independent Playwright test checks the result.

Built on CrewAI 1.14.4.

## The pipeline runs in a fixed order

Requirements come from you at run time: a file such as `specs/todo-app.md`, text on the command line, or typed in the
terminal when neither is given (Ctrl-D finishes, so blank lines between paragraphs are kept). The process is sequential:
each task writes into the sandbox and also receives the earlier tasks' outputs as context. The run pauses twice, in the
same terminal, so you can approve the PRD and the mockups, the way a product manager takes designs to the business.

```mermaid
flowchart LR
    R[/Your requirements/] --> PM[Product Manager<br/>docs/prd.md]
    PM --> A1{{You approve}}
    A1 --> UX[UI/UX Designer<br/>design/*.html]
    UX --> A2{{You approve}}
    A2 --> TL[Tech Lead<br/>docs/design.md]
    TL --> BE[Backend Engineer<br/>backend/ + start.sh]
    BE --> FE[Frontend Engineer<br/>frontend/]
    FE --> TE[Test Engineer<br/>docs/test-report.md]
```

At each pause, type feedback to have the agent revise, or press Enter to approve. `APPROVALS=off` skips both pauses
for unattended runs.

## Who does what

The Product Manager owns what to build and why; the Tech Lead owns how.

| Agent | Works from | Produces | Tools | Max steps |
|---|---|---|---|---|
| Product Manager (new) | Requirements | PRD with user stories and numbered acceptance criteria (AC-1, AC-2, ...) | none | 25 |
| UI/UX Designer (new) | PRD | One static HTML page per screen, `design/index.html`, design notes | file tools | 40 |
| Tech Lead | PRD, mockups | Stack, layout, commands, API contract under `/api`, `start.sh` spec, task split | read tools, Context7 | 30 |
| Backend Engineer | PRD, technical design | `backend/` and `start.sh` | file tools, `run_command`, Context7 | 80 |
| Frontend Engineer | PRD, mockups, technical design | `frontend/`, passing its production build | file tools, `run_command`, Context7 | 80 |
| Test Engineer | PRD, design, both engineers' reports | Automated tests and a report with one row per acceptance criterion | file tools, `run_command` | 60 |

Exact labels and button text in the requirements are copied word for word through every stage, so tests can find them.

## Agents work through general tools in one long-running container

Instead of one tool per language, agents get Claude Code style tools. Commands run with `docker exec` in a container
that stays up for the whole run, so anything installed in one step is still there in the next.

```mermaid
flowchart LR
    subgraph Host
        Crew[CrewAI agents] --> FT[list_files / read_file<br/>write_file / edit_file]
        Crew --> RC[run_command]
        Crew -.-> C7[(Context7 MCP<br/>library docs)]
        FT --> SB[(sandbox/)]
    end
    subgraph Docker["Docker container (Node 22, npm, uv)"]
        WS[(/workspace)]
    end
    RC -- docker exec --> WS
    SB <-- bind mount --> WS
    WS -- port 8000 --> P[localhost:SANDBOX_PORT]
```

- The container sees only the sandbox folder. API keys never enter it.
- The file tools refuse any path that resolves outside `sandbox/`, including through `..` or symlinks.
- `run_command` merges stderr into the output, trims long output in the middle, and stops commands at a timeout
  (300 s by default, 900 s at most). Commands must be non-interactive, and nobody starts a long-running server.
- Each run wipes `sandbox/` and starts a fresh container. The image (`node:22-bookworm` plus uv) is built once.
- If the host port is busy, the container starts without publishing it rather than failing.

## Models connect directly by default, and through OpenRouter or Ollama only when you choose

Each agent's model is a string such as `anthropic/claude-opus-5-5`. Its prefix picks the route, and one function,
`make_llm`, adds the settings that route needs, so the provider rules live in one place.

| Prefix | Route | Key in `.env` | Settings `make_llm` adds |
|---|---|---|---|
| `anthropic/` | Direct to Anthropic (default) | `ANTHROPIC_API_KEY` | `max_tokens=16000`; CrewAI's default of 4096 cuts off long tool calls |
| `openai/` | Direct to OpenAI (default) | `OPENAI_API_KEY` | `api="responses"`, so newer reasoning models can call tools |
| `openrouter/` | Through OpenRouter (opt-in) | `OPENROUTER_API_KEY` | `max_tokens=16000` for Claude models |
| `ollama/` | A local Ollama server | none | none; set a 32K+ context on the server (`OLLAMA_CONTEXT_LENGTH`) |

The first of these that is set wins:

1. `--model` (or `MODEL`): one model for every agent.
2. `--models` (or `MODELS`): a profile in `config/models/`, such as `best` or `cheaper`. Agents it leaves out keep their default.
3. `config/agents.yaml`: the defaults. Claude Opus 5.5 for five agents and GPT-5.5 for the Test Engineer.

`crewai run` passes no arguments, so it uses the environment variables. Before any agent runs, the crew prints each
agent's model and stops with a clear message if a key is missing, an agent name in a profile is wrong, or a model
prefix is unknown.

## The generated app runs as one server

Whatever stack the Tech Lead picks, one backend server on port 8000 serves both the built frontend and the API under
`/api`. `start.sh` at the sandbox root installs and builds whatever is missing, then runs that server on `0.0.0.0:8000`.

```mermaid
flowchart LR
    PW[Your Playwright test] --> B[Browser]
    B -- "/" --> S[Backend server :8000]
    B -- "/api/..." --> S
    S --> F[Built frontend]
    S --> L[App logic and storage]
```

The Playwright test finds elements by their visible labels, so the same test checks a React, Svelte or Vue frontend.
It is independent of the Test Engineer's tests: if the crew misreads a requirement, its own tests can agree with the
bug, but yours will not.

## CrewAI 1.14.4 fixes

`src/dev_team_agents/patch.py` patches two bugs at import time. Re-check both when upgrading CrewAI.

1. **MCP tool names.** Tool names are sanitized on discovery (`resolve-library-id` becomes `resolve_library_id`), and the
   sanitized name is sent back to the server, so Context7's tools fail. The patch keeps the original name for the call.
2. **OpenAI Responses API tool calls.** CrewAI returns these as `{"id", "name", "arguments"}`, which its own agent loop
   does not recognize, so an OpenAI agent's first tool call became its final answer. The patch adds the OpenAI-style
   `function` key, and converts the tool call and result messages sent back into the Responses API's `function_call`
   and `function_call_output` items.

## Testing goes from free to expensive

| Layer | What it checks | Cost | Command |
|---|---|---|---|
| 1. Tools | File tools, the path guard, limits; `run_command` against a real container | free | `uv run pytest` |
| 2. Wiring | Six agents, tools, models, task order, context, outputs, approvals; CLI input handling; the patches | free | `uv run pytest` |
| 3. One agent | The PM writes a valid PRD; a GPT-5.5 agent uses its tools before answering | cents | `LIVE=1 uv run pytest tests/test_live_agent.py` |
| 4. End to end | Full run from a spec, then `start.sh`, then the Playwright test | a few dollars | `scripts/e2e.sh specs/todo-app.md` |

Results from the end-to-end runs with the default models:

| Spec | Stack | Crew | Playwright | Notes |
|---|---|---|---|---|
| `specs/todo-app.md` | React + Vite + TypeScript, FastAPI, SQLite | 13.5 min | passed | Run before the Responses API fix: the Test Engineer returned its first tool call as its report |
| `specs/todo-app-node.md` | Svelte + Vite + TypeScript, Express, JSON file | 12 min | passed | Test Engineer wrote backend and frontend tests and a report covering all 22 acceptance criteria |

`scripts/e2e.sh` copies each run's log, app log and sandbox to `runs/<name>/`, because the next run wipes the sandbox.

## Left for later

- **Test and fix loop.** A CrewAI Flow reruns a fix task when tests fail, up to N times, decided in code.
- **Engineering Manager.** Hierarchical mode with a manager that assigns and reviews work, compared against this version.
- **Local model.** An Ollama model for the engineers. The route works, but no local model has been tested.
- **Designer screenshots.** A tool that captures each mockup so the designer can review its own work.
- **Regression run.** The original trading-account requirement from `specs/trading-accounts.md`.
