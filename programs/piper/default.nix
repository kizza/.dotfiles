{ config, lib, pkgs, ... }:

# A Piper server that keeps the voice loaded and plays what it's sent, so `piper_say` returns at once
# and the first word lands ~0.2s later — instead of ~1s loading the model and starting ffplay per
# line. It speaks one utterance at a time, so agents queue rather than talk over each other.
#
# nixpkgs' piper-tts is Linux-only, so uv pulls the pinned packages from PyPI into its cache on first
# start; nix still supplies the python and uv themselves.
#
# Each voice is a published Piper model fetched by hash, with its `.onnx.json` config kept in `voices/`
# under the name it goes by: `piper_say -v <name>`. Both land in the directory the server and `piper_say`
# read. A new voice is a url and hash below, and its config dropped in beside the others; the models are
# too large to commit.

let
  port = 5100; # 5000 is macOS' AirPlay Receiver; bin/piper_say defaults to this too
  voicesDirectory = "${config.home.homeDirectory}/.config/piper/voices";
  logFile = "${config.home.homeDirectory}/Library/Logs/piper-server.log";

  piper-server = pkgs.writeShellApplication {
    name = "piper-server";
    runtimeInputs = [ pkgs.uv ];
    text = ''
      exec uv run --no-project --python ${pkgs.python312}/bin/python3 \
        --with "piper-tts==1.4.2" --with "sounddevice==0.5.6" \
        python ${./server.py} \
          --port ${toString port} \
          --voices-directory "${voicesDirectory}" \
          --default-voice irish
    '';
  };

  voices = {
    # Alba, Scottish English, from the Rhasspy collection. Pinned to the revision before the voice was
    # retrained, so it keeps sounding the way it did.
    irish = pkgs.fetchurl {
      url = "https://huggingface.co/rhasspy/piper-voices/resolve/3475057b92be4689f5c41951c4eb91570a5f8268/en/en_GB/alba/medium/en_GB-alba-medium.onnx";
      hash = "sha256-QBNpxKgdCf3YbDLFyGRECBHb3MZkZs3i1k9xM6Zq0Ds=";
    };
    # warm-f, American English narration, by Sushanth
    warm = pkgs.fetchurl {
      url = "https://huggingface.co/sushanth9/warmf-en-us-piper/resolve/main/en_US-warmf-medium.onnx";
      hash = "sha256-p7VOt89Clp9qpYq38yXa89n79KJHt4C+2pZXWL3flnE=";
    };
    # ItsRealFortune, American English with a speaker per style: normal, joy, storytelling, angry, sad,
    # suprised (spelt so in its config) and interrogative
    fortune = pkgs.fetchurl {
      url = "https://huggingface.co/fox3000foxy/piper-checkpoints-fortune-en-multi/resolve/main/fortune-en-multi.onnx";
      hash = "sha256-lRR2hVcytOMQICV3mmNZ7/Clfg3PneB8UN7V1FbnoHk=";
    };
  };

  # The model and its config, keyed by their names in the voices directory
  voiceFiles = lib.concatMapAttrs
    (name: model: {
      "${name}.onnx" = model;
      "${name}.onnx.json" = ./voices/${name}.onnx.json;
    })
    voices;
in
{
  home.packages = [ piper-server ];

  home.file = lib.mapAttrs'
    (name: source: lib.nameValuePair ".config/piper/voices/${name}" {
      inherit source;
      force = true; # The voices were copied there by hand before they lived here
    })
    voiceFiles;

  launchd.agents.piper-server = {
    enable = true;
    config = {
      ProgramArguments = [ "${piper-server}/bin/piper-server" ];
      RunAtLoad = true;
      KeepAlive = true;
      ThrottleInterval = 30; # A missing voice would otherwise restart it every 10s
      ProcessType = "Interactive"; # Latency matters more than battery here
      # Not uv's default `~/.cache/uv`: the maintenance script removes that, and the running server
      # loads its espeak data from the cache on every line, so it would carry on answering 202 and say nothing
      EnvironmentVariables.UV_CACHE_DIR = "${config.xdg.dataHome}/piper-server/uv";
      StandardOutPath = logFile;
      StandardErrorPath = logFile;
    };
  };
}
