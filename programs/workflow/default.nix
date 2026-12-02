{ config, pkgs, ... }:

# `workflow-state`: the deterministic half of the workflow manager's standup. A launchd timer gathers what
# the manager would read — pull requests, review requests, cards, worktrees, sessions, annotations, remarks —
# into ~/.config/workflow/state.json every five minutes, and only when something changed does it notify
# Keiran and wake the manager session, through a one-shot Claude that sends it the message. A quiet day
# costs no tokens. See the manager skill's scripts/state.py for the graph and the diff; the skill for the standup.
#
# `workflow-review`: opens the reading room for each pull request Keiran was asked to review — worktree, a
# window in a review tmux session and reviewer session, the last two named for the pull request's title, and a
# paddck annotation headed with its number. Several open in stack order, and `--session` files them into a
# group of their own (`Review · <group>`), with a note and an order for its row. See the manager skill's
# scripts/review.sh.

let
  logFile = "${config.home.homeDirectory}/Library/Logs/workflow-state.log";

  workflow-state = pkgs.writeShellApplication {
    name = "workflow-state";
    runtimeInputs = [ pkgs.python312 pkgs.gh pkgs.git pkgs.tmux ];
    text = ''
      # launchd's PATH has none of these: basecamp and claude from the profile, remarks from the dotfiles
      export PATH="$HOME/.nix-profile/bin:$HOME/.dotfiles/bin:$HOME/.local/bin:$PATH"
      exec python3 ${../agentic/plugins/workflow/skills/manager/scripts/state.py} "$@"
    '';
  };

  workflow-review = pkgs.writeShellApplication {
    name = "workflow-review";
    runtimeInputs = [ pkgs.gh pkgs.git pkgs.jq pkgs.tmux ];
    text = ''
      export PATH="$HOME/.nix-profile/bin:$PATH"  # claude, for the reviewer session
      exec bash ${../agentic/plugins/workflow/skills/manager/scripts/review.sh} "$@"
    '';
  };
in
{
  home.packages = [ workflow-state workflow-review ];

  launchd.agents.workflow-state = {
    enable = true;
    config = {
      ProgramArguments = [ "${workflow-state}/bin/workflow-state" "tick" ];
      EnvironmentVariables.NODE_EXTRA_CA_CERTS = "/nix/var/nix/profiles/default/etc/ssl/certs/ca-bundle.crt";
      StartInterval = 300;
      RunAtLoad = true;
      StandardOutPath = logFile;
      StandardErrorPath = logFile;
    };
  };
}
