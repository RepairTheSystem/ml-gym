#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data
export ML_GYM_DB="$PWD/data/gym.sqlite3" ML_GYM_OFFLINE=1 PYTHONUNBUFFERED=1

# A running server inherits this lock. Stopped Codespaces leave no stale PID.
exec 9>data/ml-gym.lock
if ! flock -n 9; then
    echo 'ML Gym is starting or already running. Open port 8765 under Ports.'
    exit 0
fi

if [[ ! -x .venv/bin/python ]]; then
    python -m venv .venv
fi
export PATH="$PWD/.venv/bin:$PATH"
stamp=.venv/.mlgym-ready
if [[ ! -s static/gym.js || ! -s static/gym.css || ! -x node_modules/.bin/esbuild || ! -s "$stamp" ]] ||
        ! sha256sum --check --quiet "$stamp"; then
    # Pin the CPU build even though the shared requirements omit the local tag.
    python -m pip --isolated install --disable-pip-version-check --only-binary=:all: \
        --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu \
        'torch==2.11.0+cpu' -r distribution/requirements-lite.txt
    python -c "import torch; assert torch.__version__ == '2.11.0+cpu' and torch.version.cuda is None"
    pnpm install --frozen-lockfile
    pnpm run build
    sha256sum .devcontainer/start.sh .devcontainer/Dockerfile distribution/requirements-lite.txt \
        package.json pnpm-lock.yaml pnpm-workspace.yaml ui/* > "$stamp"
fi
if [[ "${1:-}" == --prepare-only ]]; then
    exit 0
fi

nohup python start.py --port 8765 --no-browser --offline </dev/null >data/ml-gym.log 2>&1 &
pid=$!
for _ in {1..60}; do
    kill -0 "$pid" 2>/dev/null || break
    if curl --noproxy '*' --silent --fail --max-time 1 http://127.0.0.1:8765/ | grep -q '<title>ML Gym'; then
        echo 'ML Gym is ready. Open port 8765 under Ports.'
        exit 0
    fi
    sleep 0.5
done
echo 'ML Gym failed to start. Check data/ml-gym.log.' >&2
tail -n 20 data/ml-gym.log >&2
exit 1
