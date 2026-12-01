# Prompter

Turn a rough idea into a copy-ready prompt for the right AI tool
(Claude Code, ChatGPT, Claude, Midjourney, or a research tool).

Every prompt includes **Role, Goal (with a "done" line), Context, Requirements,
Output format, and Quality check**. Risky ideas (trading, money, deleting files,
secrets, electrical work) get safety rules added automatically.

Runs offline. No API key. No cost. Python 3.10+ only, no extra packages.

## Set up on Windows (PowerShell)

1. Install Python 3.12 from python.org (tick **Add python.exe to PATH**). *This gives you the `python` command.*
2. `git clone https://github.com/ghost97867/Prompter.git; cd Prompter` *Downloads this project.*
3. `python -m prompter "logo for my electrical business"` *Builds your first prompt.*
4. Optional: `copy prompter_context.example.txt prompter_context.txt`, then edit it. *Puts your own setup into every prompt; it never leaves your PC.*
5. Optional: `pip install -e .` *Lets you type `prompter "idea"` from any folder.*

## Use it

```powershell
python -m prompter "python trading bot for my alpaca paper account"
python -m prompter "cyberpunk wallpaper of San Antonio" --tool mj --copy
python -m prompter --list-tools
python -m prompter          # asks you for the idea
```

| Option | What it does |
| --- | --- |
| `--tool NAME` / `-t` | Force a tool. Otherwise it's auto-picked from your wording. |
| `--copy` | Copies the final prompt to the clipboard. |
| `--context-file PATH` / `-c` | Use a different setup file. |
| `--list-tools` | Shows the tools and their short names. |

Output is always: **Final prompt**, then **Assumptions**, then **Tweak options** (shorter, more creative, stricter).

## Run the tests

```powershell
pip install pytest
python -m pytest -q
```

## Undo / uninstall

- If you ran `pip install -e .`: `pip uninstall prompter`
- Then delete the `Prompter` folder.

## Limits (be honest)

- Tool picking is keyword matching, not AI. Vague ideas fall back to ChatGPT; use `--tool` when it guesses wrong.
- It structures your idea; it doesn't research it. A link (e.g. a TikTok) is not opened or read.
