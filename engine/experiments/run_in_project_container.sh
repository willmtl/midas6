#!/bin/sh
# Run an engine/experiments script through `deck-stack exec backend` from a worktree the backend container does not
# mount (it then sees only the project folder): the script's text is passed with python -c, caches go to /tmp.
# usage: engine/experiments/run_in_project_container.sh engine/experiments/<name>.py [timeout_s]
exec deck-stack exec backend -- timeout "${2:-1700}" python -c "import os; os.environ['ENGINE_DATA'] = '/tmp/c'
$(cat "$1")"
