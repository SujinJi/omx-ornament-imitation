#!/usr/bin/env bash
# Train ACT on the bundled dataset.  Example: STEPS=20000 BATCH=8 bash train/train_act.sh
# Env: WORK (default ~/omx_train) DATASET STEPS BATCH WORKERS SAVE_FREQ DEVICE OUT
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${WORK:-$HOME/omx_train}"
DATASET="${DATASET:-omx_f_ornament_hang_blue1}"
STEPS="${STEPS:-20000}"; BATCH="${BATCH:-8}"; WORKERS="${WORKERS:-4}"; SAVE_FREQ="${SAVE_FREQ:-5000}"
OUT="${OUT:-$REPO_DIR/outputs/act_${DATASET}_${STEPS}}"   # must not exist yet (lerobot refuses to overwrite)
# shellcheck disable=SC1091
source "$WORK/venv/bin/activate"
export PYTHONPATH="$WORK/physical_ai_tools/lerobot/src:${PYTHONPATH:-}"
python -m lerobot.scripts.train \
  --dataset.repo_id="local/$DATASET" --dataset.root="$REPO_DIR/dataset/$DATASET" \
  --policy.type=act --policy.device="${DEVICE:-cuda}" --policy.push_to_hub=false \
  --batch_size="$BATCH" --num_workers="$WORKERS" --steps="$STEPS" --save_freq="$SAVE_FREQ" \
  --log_freq=100 --eval_freq=0 --wandb.enable=false --output_dir="$OUT"
echo "checkpoints: $OUT/checkpoints/  (use .../last/pretrained_model for inference)"
