#!/usr/bin/env bash
# Stop the local stack. `--volumes` also drops the data volumes (the model cache too).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
$COMPOSE down --remove-orphans "$@"
