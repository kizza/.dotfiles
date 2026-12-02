# zen-folders-install [--remove]
# Puts the loader into Zen.app, which Zen's own updates replace, so run it again after each update.
# macOS only lets a terminal change another app with Privacy & Security › App Management allowed.

resources=/Applications/Zen.app/Contents/Resources

if [[ ${1:-} == "--remove" ]]; then
  rm -f "$resources/config.js" "$resources/defaults/pref/config-prefs.js"
  echo "Removed; restart Zen to unload the watcher"
  exit 0
fi

mkdir -p "$resources/defaults/pref"
install -m 644 @configPrefs@ "$resources/defaults/pref/config-prefs.js"
install -m 644 @config@ "$resources/config.js"
echo "Installed; restart Zen to load the watcher"
