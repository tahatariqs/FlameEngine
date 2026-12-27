#!/usr/bin/env bash
# Sets up a blind test: Flame installed the way a buyer installs it, and a small ordinary game project to use it in.
#   scripts/blind_test.sh <new folder outside this repository> [flame_fx] [flame_motion] [flame_audio]
# Then start a fresh agent that has read nothing here, give it the folder and one of the messages in docs/blind/prompts.md.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
[ $# -ge 1 ] || { sed -n '2,4p' "$0"; exit 2; }
[ ! -e "$1" ] || { echo "$1 already exists; name a new folder" >&2; exit 2; }
mkdir -p "$1"; base=$(cd "$1" && pwd); shift
case "$base/" in "$repo"/*) rmdir "$base"; echo "The folder must be outside the repository, or the tester can read how Flame is built" >&2; exit 2;; esac
[ $# -gt 0 ] || set -- flame_fx flame_motion flame_audio

(cd "$repo" && python scripts/wheels.py --out "$base/dist")
owned=(); for part in "$@"; do owned+=("$base"/dist/"$part"-*.whl); done
python -m venv "$base/install"
"$base/install/bin/pip" install -q --find-links "$base/dist" "${owned[@]}"

mkdir -p "$base/game/src/client" "$base/game/src/server" "$base/game/vfx"
cat > "$base/game/default.project.json" <<'J'
{ "name": "my-game", "tree": { "$className": "DataModel",
  "ReplicatedStorage": { "$className": "ReplicatedStorage" },
  "ServerScriptService": { "$className": "ServerScriptService", "Server": { "$path": "src/server" } },
  "StarterPlayer": { "$className": "StarterPlayer", "StarterPlayerScripts": { "$className": "StarterPlayerScripts", "Client": { "$path": "src/client" } } } } }
J
echo 'print("client ready")' > "$base/game/src/client/init.client.luau"
echo 'print("server ready")' > "$base/game/src/server/init.server.luau"
(cd "$base/game/vfx" && "$base/install/bin/flame" init > /dev/null)
echo "game     $base/game (the tester works in $base/game/vfx; put a clip in $base/game/vfx/clips)"
echo "command  $base/install/bin/flame"
