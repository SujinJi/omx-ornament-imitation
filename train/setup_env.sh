#!/usr/bin/env bash
# Training-only environment (no ROS needed). Creates $WORK/venv and $WORK/physical_ai_tools.
#   WORK=~/omx_train  TORCH_INDEX=https://download.pytorch.org/whl/cu128  bash train/setup_env.sh
#   SKIP_PIP=1 ... only fetches/patches the source (no packages installed)
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${WORK:-$HOME/omx_train}"
TORCH_INDEX="${TORCH_INDEX:-https://download.pytorch.org/whl/cu128}"
PAT_COMMIT=96f9b1d7ceb967594b8e7f09f020fb02bf1b2b80   # ROBOTIS-GIT/physical_ai_tools, jazzy branch

mkdir -p "$WORK"; cd "$WORK"
[ -d physical_ai_tools ] || git clone https://github.com/ROBOTIS-GIT/physical_ai_tools.git
cd physical_ai_tools
git checkout -q "$PAT_COMMIT"
git submodule update --init lerobot
cd lerobot
PATCH="$REPO_DIR/patches/lerobot_pyproject.patch"
if git apply --check "$PATCH" 2>/dev/null; then git apply "$PATCH"; echo "patch applied";
else echo "patch already applied (or does not apply cleanly) - check: git -C $PWD diff --stat"; fi
cd "$WORK"
[ "${SKIP_PIP:-0}" = "1" ] && { echo "source ready in $WORK (SKIP_PIP=1)"; exit 0; }

python3 -m venv venv
# shellcheck disable=SC1091
source venv/bin/activate
pip install --upgrade pip
pip install torch==2.7.0 torchvision==0.22.0 --index-url "$TORCH_INDEX"
pip install -e physical_ai_tools/lerobot
pip install -r "$REPO_DIR/train/requirements-train.txt"   # re-pin versions that lerobot may have moved
pip check || true
python -c "import torch;print('torch',torch.__version__,'cuda',torch.cuda.is_available())"
