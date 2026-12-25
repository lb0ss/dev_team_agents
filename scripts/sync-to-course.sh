#!/usr/bin/env bash
# Copy the PR-eligible files of this project into the agents course repo, one way.
# Never edit the course copy by hand: change files here, then run this script.
# It does not commit or push; review and commit in the course repo yourself.
set -euo pipefail

PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
COURSE="${COURSE_REPO:-$HOME/repos/agents}"
FOLDER="3_crewai/community_contributions/engineering_team_extended_bosi_terry"
DEST="$COURSE/$FOLDER"
EXPECTED_BRANCH="week-3-generic-team"

[ -e "$COURSE/.git" ] || { echo "Course repo not found at $COURSE (set COURSE_REPO)."; exit 1; }
branch="$(git -C "$COURSE" branch --show-current)"
if [ "$branch" = "main" ]; then
  echo "The course repo is on main, which must mirror Ed's main. Switch to $EXPECTED_BRANCH first."; exit 1
elif [ "$branch" != "$EXPECTED_BRANCH" ]; then
  echo "Note: the course repo is on '$branch', not '$EXPECTED_BRANCH'."
fi

# Only what Ed accepts: code, configs, a short README (course/README.md) and one example spec.
# Left out: tests, uv.lock, .env*, .python-version, sandbox/, runs/, docs/, AGENTS.md, scripts/, other specs.
mkdir -p "$DEST"
rsync -a --delete --prune-empty-dirs \
  --exclude '__pycache__/' \
  --include 'pyproject.toml' --include '.gitignore' \
  --include 'specs/' --include 'specs/todo-app.md' \
  --include 'src/' --include 'src/dev_team_agents/***' \
  --exclude '*' \
  "$PROJECT/" "$DEST/"

# The course gets a short README (Ed asks for no verbose READMEs); the full one stays in this repo.
cp "$PROJECT/course/README.md" "$DEST/README.md"

# Tests are not copied, so drop the pytest settings and dev dependencies from the copy's pyproject.
awk '/^\[/ { skip = ($0 == "[dependency-groups]" || $0 == "[tool.pytest.ini_options]") } !skip' \
  "$PROJECT/pyproject.toml" | cat -s | perl -0pe 's/\n+\z/\n/' > "$DEST/pyproject.toml"

# Stop if anything personal or secret slipped in.
leaks="$(grep -rnIE \
  '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|(\+?1[ .-]?)?\(?[0-9]{3}\)?[ .-][0-9]{3}[ .-][0-9]{4}|/Users/|sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}' \
  "$DEST" | grep -v 'users\.noreply\.github\.com' || true)"
if [ -n "$leaks" ]; then
  echo "Possible personal details or secrets found; fix them in the project, then sync again:"
  echo "$leaks"
  exit 1
fi

files="$(find "$DEST" -type f | wc -l | tr -d ' ')"
lines="$(find "$DEST" -type f -exec cat {} + | wc -l | tr -d ' ')"
echo "Synced to $FOLDER: $files files, $lines lines."
echo "Ed's general limit is 10 files or 3,000 lines; CrewAI projects are exempt, but smaller is better."
git -C "$COURSE" status --short -- "$FOLDER"
