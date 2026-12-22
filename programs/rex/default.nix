{ ... }:

# Rex's key bindings, made to feel like tmux. Appearance is in the app's own settings, which the config
# file cannot set yet. `rex config check` validates the file and `rex config reload` applies it.
{
  home.file.".config/rex/init.lua".source = ./init.lua;
}
