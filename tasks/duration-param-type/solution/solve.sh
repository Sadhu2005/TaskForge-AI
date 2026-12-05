#!/usr/bin/env bash
set -euo pipefail

cd /repo
git apply --check /solution/patch.diff
git apply /solution/patch.diff
