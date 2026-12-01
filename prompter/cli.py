"""Command line: python -m prompter "your rough idea" [--tool NAME] [--copy]."""

from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys

from .builder import build_prompt, load_context
from .profiles import PROFILES


def copy_to_clipboard(text: str) -> bool:
    """Copy text to the clipboard. Returns False if no clipboard tool is available."""
    if platform.system() == "Windows":
        cmd = ["clip"]
        # clip.exe reads UTF-16 correctly; plain bytes garble non-ASCII text.
        data = text.encode("utf-16-le")
    elif shutil.which("pbcopy"):
        cmd, data = ["pbcopy"], text.encode("utf-8")
    elif shutil.which("xclip"):
        cmd, data = ["xclip", "-selection", "clipboard"], text.encode("utf-8")
    else:
        return False
    try:
        subprocess.run(cmd, input=data, check=True)
    except (OSError, subprocess.CalledProcessError):
        return False
    return True


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prompter",
        description="Turn a rough idea into a copy-ready prompt for the right AI tool.",
    )
    parser.add_argument("idea", nargs="*", help="Your rough idea. Leave empty to be asked.")
    parser.add_argument("-t", "--tool", help="Force a tool (see --list-tools). Auto-picked if left out.")
    parser.add_argument("-c", "--context-file", help="Text file describing your setup.")
    parser.add_argument("--copy", action="store_true", help="Copy the final prompt to the clipboard.")
    parser.add_argument("--list-tools", action="store_true", help="Show the tools Prompter knows.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)

    if args.list_tools:
        for p in PROFILES.values():
            aliases = f" (also: {', '.join(p.aliases)})" if p.aliases else ""
            print(f"{p.key:12} {p.name}{aliases}")
        return 0

    idea = " ".join(args.idea).strip()
    if not idea:
        try:
            idea = input("What's the idea? ").strip()
        except EOFError:
            idea = ""
    if not idea:
        print("Error: no idea given. Example: python -m prompter \"logo for my electrical business\"", file=sys.stderr)
        return 2

    try:
        context, source = load_context(args.context_file)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    using_default = source == "built-in default"

    try:
        result = build_prompt(idea, tool=args.tool, context=None if using_default else context)
    except KeyError:
        print(f"Error: unknown tool '{args.tool}'. Run with --list-tools to see options.", file=sys.stderr)
        return 2
    if not using_default:
        result.assumptions.append(f"Context loaded from {source}.")

    print(result.render())
    if args.copy:
        if copy_to_clipboard(result.prompt):
            print("\n(Final prompt copied to clipboard.)")
        else:
            print("\n(Could not copy: no clipboard tool found. Select the prompt above and copy it.)")
    return 0
