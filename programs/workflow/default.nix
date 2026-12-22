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
#
# `workflow-folders`: the reviewed pull requests as standing folders in Zen — the project's, by author, the rest
# of engineering's, and code health — each synced in merge order wherever Keiran has moved it. A review is marked
# reviewed on its paddck annotation. See the manager skill's scripts/folders.py.
#
# `workflow-model`: turns a model tier (judgement, craft, coordination, errand) into the model a harness runs it
# on. The script is built into the store; the mapping it reads, the plugin's `models.json`, is read from the live
# checkout, so moving a tier to another model needs no switch. See the charter skill's scripts/model.py.
#
# `workflow-restart`: kills a session and starts it again in its pane, with its name and arguments, so it reads its
# skills as they are now. See the charter skill's scripts/restart.py.
#
# `workflow-close-review`: clears a finished review — window, worktree, branch, annotation and Zen tab — and
# refuses one with local changes or outstanding remarks. See the manager skill's scripts/close-review.sh.

let
  logFile = "${config.home.homeDirectory}/Library/Logs/workflow-state.log";

  workflow-state = pkgs.writeShellApplication {
    name = "workflow-state";
    runtimeInputs = [ pkgs.python312 pkgs.gh pkgs.git pkgs.tmux ];
    text = ''
      # launchd's PATH has none of these: basecamp, claude and workflow-model from the profile, remarks from the dotfiles
      export PATH="$HOME/.nix-profile/bin:$HOME/.dotfiles/bin:$HOME/.local/bin:$PATH"
      exec python3 ${../agentic/plugins/workflow/skills/manager/scripts/state.py} "$@"
    '';
  };

  workflow-review = pkgs.writeShellApplication {
    name = "workflow-review";
    runtimeInputs = [ pkgs.gh pkgs.git pkgs.jq pkgs.tmux ];
    text = ''
      export PATH="$HOME/.nix-profile/bin:$PATH"  # claude and workflow-model, for the reviewer session
      exec bash ${../agentic/plugins/workflow/skills/manager/scripts/review.sh} "$@"
    '';
  };

  workflow-folders = pkgs.writeShellApplication {
    name = "workflow-folders";
    runtimeInputs = [ pkgs.python312 pkgs.gh pkgs.tmux ];
    text = ''
      export PATH="$HOME/.nix-profile/bin:$PATH"  # zen-folder
      exec python3 ${../agentic/plugins/workflow/skills/manager/scripts/folders.py} "$@"
    '';
  };

  workflow-model = pkgs.writeShellApplication {
    name = "workflow-model";
    runtimeInputs = [ pkgs.python312 ];
    text = ''
      exec python3 ${../agentic/plugins/workflow/skills/charter/scripts/model.py} "$@"
    '';
  };

  workflow-restart = pkgs.writeShellApplication {
    name = "workflow-restart";
    runtimeInputs = [ pkgs.python312 pkgs.fzf pkgs.tmux ];
    text = ''
      exec python3 ${../agentic/plugins/workflow/skills/charter/scripts/restart.py} "$@"
    '';
  };

  workflow-close-review = pkgs.writeShellApplication {
    name = "workflow-close-review";
    runtimeInputs = [ pkgs.git pkgs.tmux ];
    text = ''
      # remarks from the dotfiles, workflow-folders from the profile
      export PATH="$HOME/.nix-profile/bin:$HOME/.dotfiles/bin:$PATH"
      exec bash ${../agentic/plugins/workflow/skills/manager/scripts/close-review.sh} "$@"
    '';
  };
in
{
  home.packages = [ workflow-state workflow-review workflow-folders workflow-model workflow-restart workflow-close-review ];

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
