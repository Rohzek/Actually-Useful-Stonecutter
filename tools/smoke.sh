#!/usr/bin/env bash
# Boots a dedicated server once per difficulty and checks that every recipe loads.
# Usage: tools/smoke.sh <minecraft version>
set -euo pipefail
mc="$1"
run="versions/$mc/run"
expected=$(ls src/main/resources/data/actuallyusefulstonecutter/recipe/*_hard.json | wc -l)
mkdir -p "$run/config"
echo "eula=true" > "$run/eula.txt"
for difficulty in none easy normal hard; do
    printf '[General]\nisDebug = false\ndifficulty = "%s"\n' "$difficulty" > "$run/config/actuallyusefulstonecutter-common.toml"
    log="/tmp/server-$difficulty.log"
    timeout 600 ./gradlew ":$mc:runServer" --console=plain > "$log" 2>&1 &
    pid=$!
    until grep -qE 'Loaded [0-9]+ stonecutter recipes' "$log"; do
        kill -0 "$pid" 2>/dev/null || { tail -80 "$log"; exit 1; }
        sleep 5
    done
    # Recipes are loaded by now; this is a throwaway world, so just end the server process
    pkill -f 'net.neoforged.devlaunch.Main' || true
    wait "$pid" || true
    while pgrep -f 'net.neoforged.devlaunch.Main' > /dev/null; do sleep 2; done
    rm -rf "$run/world"
    if grep -E -A3 "(Parsing error loading recipe|Couldn't parse data file).*actuallyusefulstonecutter" "$log"; then exit 1; fi
    loaded=$(grep -oE 'Loaded [0-9]+ stonecutter recipes' "$log" | head -1 | grep -oE '[0-9]+')
    echo "$mc $difficulty: $loaded recipes"
    want=$expected
    [ "$difficulty" = none ] && want=0
    [ "$loaded" -eq "$want" ] || { echo "expected $want recipes for difficulty $difficulty"; exit 1; }
done
echo "$mc OK: $expected recipes per difficulty"
