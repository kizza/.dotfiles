{ config, edgePkgs, lib, ... }:

let
  # The channel nixpkgs-edge follows lags upstream by days. While it does, this takes the release from
  # Anthropic directly; the rest of edgePkgs stays put. Remove it once the channel prints the version:
  #
  #     nix eval --raw "github:nixos/nixpkgs/nixpkgs-unstable#claude-code.version"
  #
  # To move it on, the two values come from upstream's own manifest:
  #
  #     curl -fsSL https://downloads.claude.ai/claude-code-releases/<version>/manifest.zst.json \
  #       | jq '.platforms."darwin-arm64" | {binary, checksum}'
  claudePackage = edgePkgs.claude-code.override {
    manifest = {
      version = "2.1.354";
      platforms.darwin-arm64 = {
        binary = "claude.zst";
        checksum = "a1b0784bb7e33f44664f9d5017838ccd266b2d63264b9087eb4b24e790a58ec0";
      };
    };
  };

  # Which sender tells paddck what a session is doing: the settings hooks below, or the `paddck-state`
  # mod under `agentic/mods`. Never both, or the pane row flickers between two writers. Set by hand,
  # because whether a mod loads is also a rollout switch Anthropic serves per process: on 2.1.287 it
  # served off in about one session in five, which then has no sender and says nothing about it.
  # `claude --resume` rolls it again. To confirm a quiet row:
  #
  #     claude -p "hi" --debug-file /tmp/d.log && grep "hooks module paddck-state" /tmp/d.log
  #
  # Once the mod is trusted, delete this flag, `paddckHooks` and the six optional entries below;
  # `paddckHook` and `Notification` stay, since a standing permission prompt is the one moment a mod
  # cannot observe.
  paddckViaMod = true;

  paddckHook = {
    type = "command";
    command = "/Users/keiran/.claude/hooks/paddck-agent-state.sh";
    timeout = 10;
  };

  # SessionStart and Stop keep a hook of their own either way, so they append this rather than go
  paddckHooks = lib.optionals (!paddckViaMod) [ paddckHook ];
in

{
  home.packages = with edgePkgs; [
    claude-agent-acp
  ];

  # paddck's own file, linked so it changes with paddck; a copy here went stale silently
  home.file.".claude/hooks/paddck-agent-state.sh".source =
    config.lib.file.mkOutOfStoreSymlink
      "${config.home.homeDirectory}/Code/kizza/paddck/scripts/agents/state.sh";

  # The remarks skills live in the plugin they document, so the edit there is what the next session loads
  home.file.".claude/skills/remarks".source =
    config.lib.file.mkOutOfStoreSymlink
      "${config.home.homeDirectory}/Code/kizza/nvim/remarks.nvim/skills/remarks";

  home.file.".claude/skills/remarks-retro".source =
    config.lib.file.mkOutOfStoreSymlink
      "${config.home.homeDirectory}/Code/kizza/nvim/remarks.nvim/skills/remarks-retro";

  home.file.".claude/hooks/turn-done.sh" = {
    source = ./agentic/hooks/turn-done.sh;
    executable = true;
  };

  home.file.".claude/statusline.sh" = {
    source = ./agentic/statusline.sh;
    executable = true;
  };

  programs.claude-code = {
    enable = true;
    package = claudePackage;
    skills = import ./agentic/skills.nix { inherit lib; }; # flattened from the grouped directory

    # One AGENTS.md serves every harness; this module writes it as ~/.claude/CLAUDE.md
    context = ./agentic/AGENTS.md;

    # Written as a read-only store symlink, so changes go through `switch`, not the live file
    settings = {
      theme = "auto";

      # No `model`: new sessions take the default Claude Code ships. 835583ae090a pinned one.

      autoCompactWindow = 400000; # a token count; /autocompact's 400 means 400k here

      includeCoAuthoredBy = false;

      enabledPlugins = {
        "i-have-adhd@i-have-adhd" = true;
        "code-review-plugin@the-lookout-way" = true;
      };

      permissions = {
        # A classifier judges each action, so unlisted actions proceed without a prompt. Only user
        # settings can grant it; a repo-level value is ignored. Inspect with `claude auto-mode config`.
        defaultMode = "auto";

        # Explicit allows skip the classifier. A bare name: a tilde path never matches.
        allow = [
          "Bash(piper_say *)"
        ];
      };

      statusLine = {
        type = "command";
        command = "~/.claude/statusline.sh";
      };

      hooks = {
        # The can't-miss fallback behind the voice-intent line
        PermissionRequest = [
          {
            hooks = [
              {
                type = "command";
                command = "osascript -e 'display notification \"Claude needs permissions\" with title \"Claude Code\"'";
                async = true;
              }
            ];
          }
        ];

        SessionStart = [
          {
            matcher = "*";
            hooks = [
              {
                type = "command";
                command = "bash '/Users/keiran/.claude/hooks/herdr-agent-state.sh' session";
                timeout = 10;
              }
            ] ++ paddckHooks;
          }
        ];

        Stop = [
          {
            hooks = [
              # Spoken and on screen, silent while subagents are still running
              {type = "command"; command = "/Users/keiran/.claude/hooks/turn-done.sh"; async = true;}
            ] ++ paddckHooks;
          }
        ];

        # A permission prompt that is really standing. The mod cannot see one: `tool.check` resolves
        # before the mode decides, and `tool.call` spans the prompt and the run as one. This event is
        # late by up to a minute but true, and the mod clears it on the far side.
        Notification = [
          {
            # Without the mod, the two "turn ended" types carry their own weight again
            matcher =
              if paddckViaMod then
                "permission_prompt|agent_needs_input|elicitation_dialog|elicitation_url_dialog"
              else
                "permission_prompt|idle_prompt|agent_needs_input|elicitation_dialog|elicitation_url_dialog|agent_completed";
            hooks = [ paddckHook ];
          }
        ];
      }
      # The entries that exist only for paddck's hook; whole entries, so no key is left empty
      //
      lib.optionalAttrs (!paddckViaMod) {
        UserPromptSubmit = [ { hooks = [ paddckHook ]; } ];
        PreToolUse = [ { matcher = "AskUserQuestion"; hooks = [ paddckHook ]; } ];
        PostToolUse = [ { matcher = "AskUserQuestion"; hooks = [ paddckHook ]; } ];
        PostToolUseFailure = [ { matcher = "AskUserQuestion"; hooks = [ paddckHook ]; } ];
        SubagentStop = [ { hooks = [ paddckHook ]; } ];
        SessionEnd = [ { hooks = [ paddckHook ]; } ];
      };
    }
    # Loaded from the checkout, so an edit is what the next session loads. Colon-separated.
    // {
      env.CLAUDE_CODE_PLUGIN_DIRS = lib.concatStringsSep ":" (
        [ "/Users/keiran/.dotfiles/programs/agentic/plugins/workflow" ]
        ++ lib.optional paddckViaMod "/Users/keiran/.dotfiles/programs/agentic/mods/paddck-state"
      );
    };
  };
}
