return {
  {
    "nvim-treesitter/nvim-treesitter",
    branch = "main",
    build = ":TSUpdate",
    lazy = false,
    -- event = { "BufReadPost", "BufNewFile" }, -- does not support lazy loading

    config = function()
      local ts = require("nvim-treesitter")

      -- Parsers are built by the tree-sitter CLI with `cc`, which in a nix shell is the nix clang wrapper and
      -- links libintl from a store path the next garbage collection removes. Apple's clang links only the system.
      local apple_clang = "/Library/Developer/CommandLineTools/usr/bin/cc"
      if vim.uv.fs_stat(apple_clang) then
        vim.env.CC = apple_clang
      end

      ts.install({
        "bash",
        "c",
        "html",
        "git_rebase",
        "javascript",
        "json",
        "lua",
        "luadoc",
        "luap",
        "markdown",
        "markdown_inline",
        "nix",
        "python",
        "query",
        "regex",
        "ruby",
        "tsx",
        "typescript",
        "vim",
        "vimdoc",
        "yaml",
      })

      -- Treesitter highlighting where a parser exists; regex syntax stays as the fallback where none does
      vim.api.nvim_create_autocmd("FileType", {
        callback = function(args)
          if pcall(vim.treesitter.start, args.buf) then
            vim.bo[args.buf].syntax = "off" -- Recommended by upstream to avoid double-highlighting
          end
        end,
      })

      -- Native indentation still immature for some langs
      vim.api.nvim_create_autocmd("FileType", {
        pattern = { "python", "ruby" },
        callback = function()
          vim.bo.autoindent = true
          vim.bo.smartindent = true
        end,
      })

      -- Your custom captures
      vim.api.nvim_set_hl(0, "TSCustomMethodName", {})
      vim.api.nvim_set_hl(0, "TSCustomKeywordParameterName", {})
      vim.api.nvim_set_hl(0, "TSCustomKeywordParameterValue", {})
      vim.api.nvim_set_hl(0, "TSCustomClassMethodInvocation", {})
      vim.api.nvim_set_hl(0, "TSCustomMethod", {})

      -- matchup integration currently unstable on 0.12
      -- vim.g.matchup_treesitter_enabled = 0
    end,
  },
}
