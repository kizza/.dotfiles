# zen-folder [--sync] <label> [<url>...]
# Asks Zen for a folder of these URLs, in order, and waits to hear it was built. Without --sync a folder of that
# name is closed and rebuilt; with it the folder stays where it is and only its tabs change, so it can stand in the
# browser and be kept current. A sync may name no URLs, emptying it.

sync=false
if [[ ${1:-} == --sync ]]; then
  sync=true
  shift
fi

if [[ $# -lt 1 || ($sync == false && $# -lt 2) ]]; then
  echo "usage: zen-folder [--sync] <label> [<url>...]" >&2
  exit 64
fi

if [[ ! -f /Applications/Zen.app/Contents/Resources/config.js ]]; then
  echo "Zen hasn't got the folder watcher: run zen-folders-install, then restart Zen" >&2
  exit 1
fi

label=$1
shift

inbox="$HOME/.local/state/zen-folders/inbox"
mkdir -p "$inbox"
chmod 700 "$inbox"

# Written under a dot-name and renamed, so the watcher never reads half a request.
draft=$(mktemp "$inbox/.request.XXXXXX")
jq -n --arg label "$label" --argjson sync "$sync" '{label: $label, urls: $ARGS.positional, sync: $sync}' \
  --args "$@" > "$draft"
request="${draft%/*}/${draft##*.}.json"
mv "$draft" "$request"

for _ in $(seq 75); do
  sleep 0.2
  if [[ -f "${request%.json}.failed" ]]; then
    echo "Zen couldn't build $label: $(cat "${request%.json}.failed")" >&2
    rm "${request%.json}.failed"
    exit 1
  fi
  if [[ ! -f "$request" ]]; then
    if [[ $sync == true ]]; then echo "Synced $label to $# tabs"; else echo "Opened $# tabs in $label"; fi
    exit 0
  fi
done

echo "Zen didn't pick it up within 15 seconds; it's left in the inbox and will open when Zen next starts" >&2
exit 1
