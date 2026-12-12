#!/usr/bin/env bash
# Exercise the packaged installer against the locally built wheel in an isolated profile.
set -euo pipefail

dist=$(cd "$1" && pwd)
sandbox=$(mktemp -d)
export HOME="$sandbox/user home" TMPDIR="$sandbox/tmp"
mkdir -p "$HOME" "$TMPDIR" "$sandbox/project"
cd "$sandbox/project"
export DIST="$dist"
# Network boundary only. The installer, hash checks, uv, interpreter and launcher are real.
curl() {
    local output=''
    while (( $# )); do
        if [[ $1 == --output ]]; then output=$2; shift 2; continue; fi
        if [[ $1 == https://andycraft.andyforge.com/dist/*/*.whl ]]; then
            cp "$DIST/${1##*/}" "$output"
            if [[ ${CORRUPT:-} == 1 ]]; then printf broken >> "$output"; fi
            return
        fi
        shift
    done
    return 1
}
export -f curl
case "$(uname -s)" in
    Linux) bin="$HOME/.local/bin" ;;
    *) bin="$HOME/bin" ;;
esac
script="$dist/delivery/install"
bash -n "$script"
if CORRUPT=1 bash "$script" --no-launch > "$sandbox/reject.log" 2>&1; then
    echo "Installer accepted corrupt wheel" >&2
    exit 1
fi
grep -q 'SHA-256 mismatch' "$sandbox/reject.log"
[[ ! -e "$bin/andycraft" ]]
bash -s -- --no-launch < "$script"
"$bin/andycraft" --version
bash "$script" --no-launch
[[ $("$bin/andycraft" facts --json) == '[]' ]]
[[ -z $(ls -A) ]]
[[ -z $(ls -A "$TMPDIR") ]]
if [[ -f "$HOME/.bashrc" ]]; then
    [[ $(grep -c '# AndyCraft$' "$HOME/.bashrc") == 1 ]]
    bash --noprofile --norc -c '. "$HOME/.bashrc"; andycraft --version'
fi
printf 'legacy launcher\n' > "$bin/andycraft"
if bash "$script" --no-launch > "$sandbox/reject.log" 2>&1; then exit 1; fi
grep -q 'not managed' "$sandbox/reject.log"
[[ $(cat "$bin/andycraft") == 'legacy launcher' ]]
echo "Installer smoke test OK"
