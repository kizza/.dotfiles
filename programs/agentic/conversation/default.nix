{ pkgs, ... }:

# `conversation`: talk with a running Claude session out loud. Keiran dictates with VoiceInk on Right
# Option, the words are typed into the session's tmux pane, and the session speaks for itself through
# piper-server (programs/piper) with `piper_say`. See conversation.py for how the pieces fit, and the
# `speaking` skill for how a session talks.

let
  # Karabiner's shell has neither aerospace (self-installed to ~/.local/bin) nor the nix profile on PATH
  userPath = ''export PATH="$HOME/.local/bin:$HOME/.nix-profile/bin:$PATH"'';

  conversation = pkgs.writeShellApplication {
    name = "conversation";
    runtimeInputs = [ pkgs.uv pkgs.fzf pkgs.tmux ];
    text = ''
      ${userPath}
      exec uv run --no-project --python ${pkgs.python312}/bin/python3 \
        --with "prompt_toolkit==3.0.52" \
        python ${./conversation.py} \
          --piper-url http://127.0.0.1:5100 \
          "$@"
    '';
  };

  # A session shows something in the conversation window while it speaks: arguments or stdin, printed as they
  # are. Without a conversation running it shows nothing and says nothing.
  conversation-show = pkgs.writeShellApplication {
    name = "conversation-show";
    text = ''
      show="$HOME/.local/state/conversation/show"
      [[ -p "$show" ]] || exit 0
      if [[ $# -gt 0 ]]; then printf '%s\n' "$*" > "$show"; else cat > "$show"; fi
    '';
  };

  # Karabiner runs this as Right Option goes down, before VoiceInk starts recording. Without a
  # conversation running it does nothing, so push-to-talk behaves as it always has.
  conversation-listen = pkgs.writeShellApplication {
    name = "conversation-listen";
    text = ''
      ${userPath}
      state="$HOME/.local/state/conversation"

      pid="$(cat "$state/pid" 2>/dev/null)" || exit 0
      kill -0 "$pid" 2>/dev/null || exit 0

      conversation_window="$(cat "$state/window")"
      focused_window="$(aerospace list-windows --focused --format '%{window-id}')"

      if [[ "$focused_window" != "$conversation_window" ]]; then
        echo "$focused_window" > "$state/return-to"
        aerospace focus --window-id "$conversation_window"
      fi

      kill -USR1 "$pid"
    '';
  };
in
{
  home.packages = [ conversation conversation-show conversation-listen ];
}
