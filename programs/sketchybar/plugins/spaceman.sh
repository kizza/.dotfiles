#!/bin/sh

# The visible workspace on each display, such as `2,5`; empty when the agent is down
ACTIVE=$(spaceman ctl status 2>/dev/null | sed -n 's/.*"active_workspaces":\[\([^]]*\)\].*/\1/p')

# Every item is set in one call, rather than a sketchybar process per workspace each second
set --
for sid in 1 2 3 4 5; do
  case ",$ACTIVE," in
    *",$sid,"*)
      FG="0xFFFFFFFF"
      BG="0x90$BASE16_COLOR_0E_HEX"
      ;;
    *)
      FG="0xF0$BASE16_COLOR_07_HEX"
      BG="0x60$BASE16_COLOR_02_HEX"
      ;;
  esac
  set -- "$@" --set "space.$sid" label.color="$FG" background.color="$BG"
done

sketchybar "$@"
