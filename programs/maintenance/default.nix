{ pkgs, lib, ... }:

{
  home.packages = [
    (pkgs.writeScriptBin "maintain-nix" (builtins.readFile ./maintain-nix))
  ] ++ lib.optional pkgs.stdenv.hostPlatform.isLinux (pkgs.writeScriptBin "maintain-linux" (builtins.readFile ./maintain-linux));
}
