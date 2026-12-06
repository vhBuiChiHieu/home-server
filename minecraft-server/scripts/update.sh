#!/usr/bin/env bash
# Run as the SSH owner, never as the Minecraft service user.
set -euo pipefail
[[ $EUID -ne 0 ]] || { echo 'Run as the SSH owner; the script invokes sudo when needed' >&2; exit 1; }
action=${1:-check}
expected=${2:-}
case "$action" in check|deploy|status) ;; *) echo 'Usage: bash scripts/update.sh check|deploy|status [expected-commit]' >&2; exit 2;; esac
project=$(cd "$(dirname "$0")/.." && pwd)
repo=$(git -C "$project" rev-parse --show-toplevel)
[[ "$project" == "$repo/minecraft-server" ]] || { echo 'Unexpected checkout layout' >&2; exit 1; }
exec 9>"$(git -C "$repo" rev-parse --absolute-git-dir)/minecraft-update.lock"
flock -n 9 || { echo 'Another update is running' >&2; exit 1; }
cd "$repo"
[[ $(git branch --show-current) == main ]] || { echo 'Checkout must be on main' >&2; exit 1; }
[[ -z $(git status --porcelain --untracked-files=all) ]] || { echo 'Checkout has local changes; refusing update' >&2; exit 1; }
if [[ "$action" != status ]]; then
    export GIT_TERMINAL_PROMPT=0
    git fetch --prune origin
    target=$(git rev-parse origin/main)
    [[ -z "$expected" || "$expected" == "$target" ]] || { echo 'Remote changed since Windows check; retry' >&2; exit 1; }
    git merge-base --is-ancestor HEAD "$target" || { echo 'Local main has diverged; refusing update' >&2; exit 1; }
    git merge --ff-only "$target"
fi
commit=$(git rev-parse HEAD)
sudo -n python3 "$project/scripts/update-runtime.py" "$action" "$repo" "$commit"
