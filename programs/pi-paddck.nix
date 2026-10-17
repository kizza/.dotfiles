{ config, ... }:

# Imported only on hosts with a paddck checkout: building the link anywhere else fails on a path it cannot reach.
{
  # Changes to paddck's lifecycle vocabulary reach the next Pi session without a Home Manager switch, just as
  # opencode's adapter does.
  home.file.".pi/agent/extensions/paddck.js".source =
    config.lib.file.mkOutOfStoreSymlink
      "${config.home.homeDirectory}/Code/kizza/paddck/scripts/agents/pi.js";
}
