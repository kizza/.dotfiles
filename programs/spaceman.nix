{ config, pkgs, lib, ... }:

let
  version = "0.3.11";
  # The stable channel of Spaceman's own release service redirects to this content-addressed zip; GitHub's
  # releases page stopped at 0.3.8. Resolve the next one with
  #   curl -sI https://anoma.ly/release/spaceman/desktop/stable/macos-arm64
  releaseSha256 = "ebeb0b8784d8b7da476fcacafd09ba4a75cb0d5dbf8c56152ce844b3d0c0c52f";

  # anomalyco/spaceman isn't in nixpkgs, so this wraps the signed release build. Home Manager copies it into
  # `~/Applications/Home Manager Apps`; bump `version` and `hash` to upgrade, as the app's own updater can't
  # write to the store.
  spaceman = pkgs.stdenv.mkDerivation {
    pname = "spaceman";
    inherit version;

    src = pkgs.fetchurl {
      url = "https://anoma.ly/release/spaceman/files/${releaseSha256}/Spaceman.zip";
      hash = "sha256-6+sLh4TYt9pHb8rK/Qm6SnXLDV2/jFYVLOhEs9DAxS8=";
    };

    nativeBuildInputs = [ pkgs.unzip ];
    sourceRoot = ".";

    # Stripping or patching would break the bundle's code signature.
    dontFixup = true;

    installPhase = ''
      mkdir -p $out/Applications
      cp -R Spaceman.app $out/Applications/

      mkdir -p $out/bin
      ln -s $out/Applications/Spaceman.app/Contents/MacOS/spaceman $out/bin/spaceman
    '';

    meta.platforms = [ "aarch64-darwin" ];
  };

  # Absolute paths because these scripts may run from launchd's PATH, which carries neither the nix
  # profile nor ~/.local/bin
  spacemanBin = "${spaceman}/bin/spaceman";
  aerospaceBin = "${pkgs.aerospace}/bin/aerospace";

  # Spaceman is tried by hand beside AeroSpace, which stays the manager started at login. The copy in
  # Home Manager Apps is opened rather than the store path, whose path changes with every upgrade, so
  # System Settings keeps one Accessibility entry for it.
  startSpaceman = pkgs.writeShellScriptBin "start-spaceman" ''
    # Spaceman swipes between workspaces itself
    /usr/bin/pkill -x SwipeAeroSpace || true
    # Two managers must never move the same windows
    ${aerospaceBin} enable off || true

    # The updater would replace a bundle Home Manager owns, and fail at it; the version is this file's
    /usr/bin/open --env SPACEMAN_DISABLE_UPDATES=1 -a "$HOME/Applications/Home Manager Apps/Spaceman.app"

    # The bar picks its workspace items by whichever manager is running when it starts
    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
      /usr/bin/pgrep -x spaceman-agent >/dev/null 2>&1 && break
      sleep 0.25
    done

    # Detached, as AeroSpace's exec-and-forget runs it; exec'd it would hold this terminal for the bar's whole life
    ${config.sketchybar.start}/bin/start-sketchybar >/dev/null 2>&1 </dev/null &
    disown
  '';

  # Pausing restores every parked window, so quitting only once the agent is paused and idle never strands
  # one off-screen
  stopSpaceman = pkgs.writeShellScriptBin "stop-spaceman" ''
    paused_and_idle() {
      status="$(${spacemanBin} ctl status 2>/dev/null)" || return 1
      case "$status" in *'"mode":"paused"'*) ;; *) return 1 ;; esac
      case "$status" in *'"busy":false'*) return 0 ;; *) return 1 ;; esac
    }

    if /usr/bin/pgrep -x spaceman-agent >/dev/null 2>&1; then
      # Nothing here registers Spaceman at login, but its menu and setup tour can
      if ${spacemanBin} ctl settings 2>/dev/null | /usr/bin/grep -q '"launch_at_login":"enabled"'; then
        echo "Spaceman is set to launch at login; turn it off from its menu bar item" >&2
      fi

      ${spacemanBin} ctl pause

      attempts=0
      until paused_and_idle; do
        attempts=$((attempts + 1))
        if [ "$attempts" -ge 60 ]; then
          echo "Spaceman didn't pause within 30 seconds; leaving it and AeroSpace as they are" >&2
          exit 1
        fi
        sleep 0.5
      done

      ${spacemanBin} ctl quit

      for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
        /usr/bin/pgrep -x spaceman-agent >/dev/null 2>&1 || break
        sleep 0.5
      done
    fi

    ${aerospaceBin} enable on || true

    # Restarting the server brings SwipeAeroSpace and the bar back through after-startup-command
    exec ${config.home.profileDirectory}/bin/start-aerospace
  '';

  # Define apps that should float
  floatingApps = [
    "com.1password.1password"
    "com.apple.Preview"
    "com.apple.QuickTimePlayerX"
    "com.apple.TextEdit"
    "com.apple.finder"
    "com.getcleanshot.app-setapp"
    "com.google.chrome.for.testing"
    "com.macpaw.CleanMyMac-setapp"
    "com.microsoft.Excel"
    "com.microsoft.teams2"
    "com.postmanlabs.mac"
    "com.runningwithcrayons.Alfred-Preferences"
    "io.robbie.HomeAssistant"
    "md.obsidian"
    "ru.keepcoder.Telegram"
  ];

  mkFloatingRule = appId: {
    bundle_id = appId;
    action = "float";
  };

  # Every new window of the app, not only its first
  mkRoutingRule = appId: workspace: {
    bundle_id = appId;
    action = "route";
    inherit workspace;
    windows = "all";
  };

  routingRules = [
    (mkRoutingRule "com.mitchellh.ghostty" 1)
    (mkRoutingRule "com.google.Chrome" 1)
    (mkRoutingRule "app.zen-browser.zen" 2)
    (mkRoutingRule "company.thebrowser.Browser" 2)
    (mkRoutingRule "com.microsoft.Outlook" 3)
    (mkRoutingRule "com.tinyspeck.slackmacgap" 3)
  ];

  # Built-in shortcuts stay on; these claim their chords first, so AeroSpace's keys behave the same
  bindings = {
    "alt+2" = "switch 2";
    "alt+3" = "switch 3";
    "alt+4" = "switch 4";
    "alt+5" = "switch 5";
    # AeroSpace's send mode, as one chord
    "alt+shift+1" = "move 1";
    "alt+shift+2" = "move 2";
    "alt+shift+3" = "move 3";
    "alt+shift+4" = "move 4";
    "alt+shift+5" = "move 5";
    # Focus
    "alt+h" = "focus left";
    "alt+j" = "focus down";
    "alt+k" = "focus up";
    "alt+l" = "focus right";
    # Move
    "alt+down" = "move-direction down";
    "alt+up" = "move-direction up";
    "alt+left" = "move-direction left";
    "alt+right" = "move-direction right";
    # Approximates moving to the next or previous monitor: 5 is the secondary display's workspace
    "alt+ctrl+down" = "move 5 --follow";
    "alt+ctrl+up" = "move 1 --follow";
    # Arrange
    # Three quarters of the main display's tiling width (2560 less the outer gaps), in place of accordion,
    # which Spaceman lacks; the binding only takes points, so the built-in display clamps it to full width
    "alt+/" = "resize width 1873";
    "alt+=" = "balance"; # In place of the built-in grow
    "alt+-" = "resize shrink"; # 50 points at a time, not 200
    "alt+shift+=" = "resize grow"; # Plus
    "alt+return" = "fullscreen"; # Every tile on the workspace, the focused one raised
    "alt+backspace" = "float";
  };

  settings = {
    version = 1;
    settings = {
      layout = "dwindle";
      trackpad_swipe = true; # Three fingers, SwipeAeroSpace's count; macOS must give the gesture up
      gaps = {
        inner = 12;
        outer = 6;
        right = 56; # Sketchybar gap
      };
    };
    shortcuts = {
      defaults = true;
      inherit bindings;
    };
    rules = (map mkFloatingRule floatingApps) ++ routingRules;
    labs.route_all_windows = true; # Without it 0.3.8 routes only an app's first window
    workspaces = [
      { workspace = 1; monitor = "main"; } # Code
      { workspace = 2; monitor = "main"; } # Browse
      { workspace = 3; monitor = "main"; } # Comms
      { workspace = 4; monitor = "main"; }
      { workspace = 5; monitor = "secondary"; } # Spaceman's default puts it on main
    ];
  };
in
{
  # The bar reaches the CLI through here — modules can't share a let binding
  options.spaceman.package = lib.mkOption {
    type = lib.types.package;
    internal = true;
  };

  config = {
    spaceman.package = spaceman;

    home.packages = [
      spaceman
      startSpaceman
      stopSpaceman
    ];

    # A writable copy rather than a store symlink: Spaceman's settings window writes the file, and fails on a
    # read-only one. Spaceman reloads it live. A copy that has been edited since the last switch is left alone,
    # with the fresh one beside it, so a change made in the window or by hand is never silently thrown away.
    home.activation.spacemanConfig = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
      directory="$HOME/Library/Application Support/Spaceman"
      current="$directory/config.toml"
      previous="$directory/config.generated.toml"
      generated=${(pkgs.formats.toml { }).generate "spaceman-config.toml" settings}

      run mkdir -p "$directory"
      if [ -L "$current" ] || [ ! -e "$current" ] || [ ! -e "$previous" ] || cmp -s "$current" "$previous"; then
        run install -m 644 "$generated" "$current"
      else
        echo "Spaceman: config.toml has local edits, so it was left alone; diff it against config.generated.toml"
      fi
      run install -m 644 "$generated" "$previous"
    '';
  };
}
