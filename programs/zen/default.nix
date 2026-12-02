{ pkgs, ... }:

# Lets an agent lay pull requests out in Zen as a folder, in stack order, without a port. Zen's autoconfig
# (`config.js` in its app bundle) loads `watcher.js` at startup, which checks an inbox every ten seconds and builds
# each request through Zen's own `gZenFolders` — internal code a Zen update could change.
#
#   zen-folder <label> <url>...    drops a request in ~/.local/state/zen-folders/inbox and waits for it
#   zen-folders-install [--remove] puts the loader into Zen.app; again after each Zen update

let
  zen-folder = pkgs.writeShellApplication {
    name = "zen-folder";
    runtimeInputs = [ pkgs.jq ];
    text = builtins.readFile ./zen-folder.sh;
  };

  zen-folders-install = pkgs.writeShellApplication {
    name = "zen-folders-install";
    text = builtins.replaceStrings [ "@config@" "@configPrefs@" ] [ "${./config.js}" "${./config-prefs.js}" ]
      (builtins.readFile ./zen-folders-install.sh);
  };
in
{
  home.packages = [ zen-folder zen-folders-install ];

  xdg.configFile."zen-folders/watcher.js".source = ./watcher.js;
}
