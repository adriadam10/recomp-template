#!/usr/bin/env bash
# The game open, hidden and taking orders: look at a scene, decide what to press, press it, look again.
# Why: a run with its presses written beforehand is blind, and each try starts from the beginning again.
# Usage: tools/live.sh start                 (DATA: the data folder, data/ by default; WINDOW=1: in sight. PROGRAM: another build)
#        tools/live.sh do "ORDER;ORDER..."   waits until they are done and names a picture of the window
#        tools/live.sh stop
# Orders: runtime/live.h.
set -euo pipefail
cd "$(dirname "$0")/.."
data=$(realpath -m "${DATA:-data}") dir=$PWD/scratchpad/live program=${PROGRAM:-build/example-recomp}
running() { [ -s "$dir/pid" ] && kill -0 "$(cat "$dir/pid")" 2> /dev/null; }
case ${1:-} in
start)
    if running; then echo "already open: tools/live.sh stop"; exit 1; fi
    [ -e "$data/ready" ] || { echo "$data is not set up: python3 tools/prepare.py --game=COPY --data $data"; exit 1; }
    rm -rf "$dir"; mkdir -p "$dir"; : > "$dir/orders"
    hidden=(SDL_VIDEO_DRIVER=offscreen SDL_AUDIO_DRIVER=dummy)
    [ -z "${WINDOW:-}" ] || hidden=()
    env "${hidden[@]}" RECOMP_LIVE="$dir/orders" setsid nohup "$program" --play --data "$data" > "$dir/run.log" 2>&1 < /dev/null &
    echo $! > "$dir/pid"
    for _ in {1..100}; do grep -q 'game: running' "$dir/run.log" && { echo "open; log in $dir/run.log"; exit 0; }; sleep 0.1; done
    echo "it did not open:"; tail "$dir/run.log"; exit 1 ;;
do)
    running || { echo "not open: tools/live.sh start"; exit 1; }
    rm -f "$dir/last.png"
    { tr ';' '\n' <<< "${2:-WAIT 1}"; echo "SHOT $dir/last.png"; } >> "$dir/orders"
    until [ -e "$dir/last.png" ]; do running || { echo "the game ended:"; tail "$dir/run.log"; exit 1; }; sleep 0.1; done
    echo "$dir/last.png" ;;
stop) if running; then kill "$(cat "$dir/pid")"; fi; rm -f "$dir/pid" ;;
*) sed -n '2,8p' "$0"; exit 2 ;;
esac
