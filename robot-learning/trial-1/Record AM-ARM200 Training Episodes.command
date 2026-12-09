#!/bin/zsh
set -e -o pipefail
trial_dir="${0:A:h}"
environment="${AM_ARM_CONDA_PREFIX:-${CONDA_PREFIX:-$HOME/miniforge3/envs/lerobot_alohamini}}"
python="$environment/bin/python"
if [[ ! -x "$python" ]]; then
    print -u2 "Set AM_ARM_CONDA_PREFIX to the lerobot_alohamini Conda environment."
    exit 1
fi
if [[ -z "${AM_ARM_LEADER_PORT:-}" || -z "${AM_ARM_FOLLOWER_PORT:-}" ]]; then
    "$python" -m serial.tools.list_ports -v
    if [[ -z "${AM_ARM_LEADER_PORT:-}" ]]; then
        read 'AM_ARM_LEADER_PORT?Leader /dev/cu.* port: '
    fi
    if [[ -z "${AM_ARM_FOLLOWER_PORT:-}" ]]; then
        read 'AM_ARM_FOLLOWER_PORT?Follower /dev/cu.* port: '
    fi
fi
export AM_ARM_LEADER_PORT AM_ARM_FOLLOWER_PORT
export PATH="$environment/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
export HF_DATASETS_CACHE="$(mktemp -d /private/tmp/am-arm200-datasets-cache.XXXXXX)"
"$python" -B -u "$trial_dir/scripts/record_collection.py" 2>&1 | (trap '' INT; exec tee -a "$trial_dir/scripts/collection.log")
