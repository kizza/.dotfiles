# Substring history search
bindkey '^[[A' history-substring-search-up
bindkey '^[[B' history-substring-search-down
bindkey '^P' history-substring-search-up
bindkey '^N' history-substring-search-down

bindkey '\^U' history-substring-search-down

bindkey -M vicmd 'k' history-substring-search-up
bindkey -M vicmd 'j' history-substring-search-down

# Shift tab (zsh tab completion)
bindkey '^[[Z' reverse-menu-complete

# A paste's end marker that arrives after the paste widget has finished would otherwise fall back to
# a bare escape and run `201~` in command mode, which swaps the case of the last pasted character
paste-end-ignore () { }
zle -N paste-end-ignore
bindkey -M viins '^[[201~' paste-end-ignore
bindkey -M vicmd '^[[201~' paste-end-ignore
