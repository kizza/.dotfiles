-- Rex, made to feel like tmux. The prefix is ctrl+b and starts every sequence; the keys after it are
-- tmux's, the ones the tmux config binds and the defaults it relies on. A line this file leaves out
-- has no counterpart in Rex: the starred-window ring, paddck's rotate, the named layouts.

-- Programs that use ctrl+b themselves still receive it.
rex.bind("ctrl+b>ctrl+b", "pane.send_key", { key = "ctrl+b" })

-- Panes. ctrl+hjkl move between panes, and between vim's splits while vim has the pane: the key goes
-- to vim when vim is the pane's foreground program, as tmux's is_vim check did. Only an action can ask
-- the client to do something, so the keys bind to one.
local function vim_has(ctx)
  if not ctx.block_id then return false end
  local ok, process = pcall(function() return rex.block(ctx.block_id):process() end)
  local name = ok and process and process.foreground and process.foreground.name or ""
  return name:match("^n?vim$") ~= nil or name:match("^g?vim") ~= nil
end

rex.action{
  name = "focus_or_vim",
  title = "Focus Pane, or Vim Split",
  run = function(ctx, args)
    if vim_has(ctx) then
      rex.client.queue("pane.send_key", { key = args.key })
    else
      rex.client.queue("pane.focus", { direction = args.direction })
    end
  end,
}
rex.bind("ctrl+h", "focus_or_vim", { direction = "left", key = "ctrl+h" })
rex.bind("ctrl+j", "focus_or_vim", { direction = "down", key = "ctrl+j" })
rex.bind("ctrl+k", "focus_or_vim", { direction = "up", key = "ctrl+k" })
rex.bind("ctrl+l", "focus_or_vim", { direction = "right", key = "ctrl+l" })

rex.bind("ctrl+b>shift+'", "pane.split", { direction = "down" })   -- "
rex.bind("ctrl+b>shift+5", "pane.split", { direction = "right" })  -- %
rex.bind("ctrl+b>x", "client.close")                                -- the pane, or the tab when it is the last one
rex.bind("ctrl+b>shift+1", "pane.close_others")                    -- !
rex.bind("ctrl+b>z", "pane.zoom")
rex.bind("ctrl+b>o", "pane.focus_next")
rex.bind("ctrl+b>=", "pane.balance")
rex.bind("ctrl+b>[", "pane.copy_mode.enter")
rex.bind("ctrl+b>]", "pane.paste")

-- Tabs, which tmux calls windows
rex.bind("ctrl+b>c", "client.tab.new")
rex.bind("ctrl+b>shift+7", "client.tab.close")                     -- &
rex.bind("ctrl+b>n", "client.tab.next")
rex.bind("ctrl+b>p", "client.tab.previous")
rex.bind("alt+shift+[", "client.tab.previous")                     -- M-{
rex.bind("alt+shift+]", "client.tab.next")                         -- M-}
rex.bind("ctrl+b>shift+[", "client.tab.move", { direction = "backward" })
rex.bind("ctrl+b>shift+]", "client.tab.move", { direction = "forward" })
rex.bind("ctrl+b>,", "client.tab.rename")
for index = 1, 9 do
  rex.bind("ctrl+b>" .. index, "client.tab.goto", { index = index })
end

-- A tab with Claude already running in it, tmux's prefix C
rex.action{
  name = "claude_tab",
  title = "New Tab with Claude",
  run = function(ctx)
    local cwd = rex.block() and rex.block():pwd() or nil
    rex.session.new_window{
      layout = { block = { flavor = "com.superlogical.terminal.shell", options = { command = { "claude" }, cwd = cwd and cwd.pwd or nil } } },
    }
    return true
  end,
}
rex.bind("ctrl+b>shift+c", "claude_tab")

-- Sessions
rex.bind("ctrl+b>s", "session.switch")
rex.bind("ctrl+b>w", "session.switch")
rex.bind("ctrl+b>shift+n", "session.new")                          -- N
rex.bind("ctrl+b>shift+4", "session.rename")                       -- $
rex.bind("ctrl+b>d", "client.window.close")                         -- detach: the session stays on the server

-- Rex itself
rex.bind("ctrl+b>shift+r", "client.config.reload")
rex.bind("ctrl+b>;", "client.settings")
