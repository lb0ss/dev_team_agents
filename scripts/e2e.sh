#!/usr/bin/env bash
# Full paid run: the whole team builds an app from a spec, then Playwright clicks through it.
#   scripts/e2e.sh specs/todo-app.md [name]
# Keys come from the environment or .env. Approvals are off. The finished sandbox is copied to runs/<name>/.
set -uo pipefail

cd "$(dirname "$0")/.."
SPEC="${1:?usage: scripts/e2e.sh <spec> [name]}"
NAME="${2:-$(basename "$SPEC" .md)}"
export APPROVALS=off SANDBOX_PORT="${SANDBOX_PORT:-18000}"
CONTAINER=dev-team-agents-sandbox
URL="http://localhost:$SANDBOX_PORT"
OUT="runs/$NAME"
mkdir -p "$OUT"

echo "== Crew run: $SPEC"
start=$(date +%s)
uv run run_crew "$SPEC" 2>&1 | tee "$OUT/crew.log"
crew_status=${PIPESTATUS[0]}
echo "Crew finished with status $crew_status after $(( $(date +%s) - start ))s."

echo "== Starting the app with start.sh"
docker exec -d -w /workspace "$CONTAINER" bash -lc "bash start.sh > /workspace/.app.log 2>&1"
up=0
for _ in $(seq 1 120); do
  if curl -fs -o /dev/null "$URL/"; then up=1; break; fi
  sleep 2
done

e2e_status=1
if [ "$up" = 1 ]; then
  echo "== Playwright against $URL"
  APP_URL="$URL" uv run pytest tests/e2e -v 2>&1 | tee "$OUT/e2e.log"
  e2e_status=${PIPESTATUS[0]}
else
  echo "The app did not answer on $URL within 4 minutes."
fi

docker exec "$CONTAINER" bash -lc "cat /workspace/.app.log" > "$OUT/app.log" 2>&1
rsync -a --exclude node_modules --exclude .venv sandbox/ "$OUT/sandbox/"
docker rm -f "$CONTAINER" > /dev/null

echo "== $NAME: crew status $crew_status, app up $up, e2e status $e2e_status. Output in $OUT/"
[ "$crew_status" = 0 ] && [ "$e2e_status" = 0 ]
