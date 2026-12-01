"""Build a structured, copy-ready prompt from a rough idea.

Every prompt has: Role, Goal (with a "done" line), Context, Requirements,
Output format, and Quality check. Risky topics (money, trading, security,
deleting things) get safeguards added instead of being refused.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .profiles import PROFILES, Profile, get_profile

DEFAULT_TOOL = "chatgpt"

# Generic on purpose: personal details belong in a local context file,
# never in this public repo.
DEFAULT_CONTEXT = (
    "I use a Windows 11 PC. I am not a programmer, so explain things plainly. "
    "I value my time, so prefer the simplest approach that works."
)

CONTEXT_FILENAME = "prompter_context.txt"

ROLES = {
    "coding": "You are a senior software engineer who teaches beginners and writes safe, tested code.",
    "image": "You are an expert AI art director who writes precise image-generation prompts.",
    "writing": "You are a professional writer and editor with a plain, punchy style.",
    "chat": "You are a sharp, honest advisor who gives direct answers and flags risks.",
}

# (trigger words, safeguard lines). Word-boundary matched against the idea.
SAFEGUARDS: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    (
        ("trading", "trade", "trader", "stock", "stocks", "crypto", "bitcoin", "forex",
         "invest", "investing", "money", "brokerage", "alpaca", "broker"),
        (
            "SAFETY: Paper trading / simulation only. Never place real-money orders.",
            "SAFETY: Never hard-code API keys; read them from environment variables or a "
            ".env file that is listed in .gitignore.",
            "SAFETY: Include a kill switch and a max-loss / max-position limit.",
            "SAFETY: State plainly that backtest results do not predict live results.",
        ),
    ),
    (
        ("delete", "remove", "wipe", "registry", "uninstall", "overwrite", "cleanup"),
        (
            "SAFETY: Make a backup before deleting or overwriting anything, and show me the "
            "list of what will be affected before doing it.",
        ),
    ),
    (
        ("password", "passwords", "login", "hack", "security", "firewall", "vpn", "token",
         "tokens", "secret", "secrets", "credential", "credentials"),
        (
            "SAFETY: Never print, log, or commit secrets. Use the OS credential store or "
            "environment variables.",
        ),
    ),
    (
        ("wiring", "electrical", "breaker", "panel", "circuit", "voltage", "outlet"),
        (
            "SAFETY: Follow NEC and local code. Flag anything that needs a licensed "
            "electrician or a permit. De-energize and verify before touching conductors.",
        ),
    ),
]

ASPECT_HINTS = [
    (("wallpaper", "desktop", "youtube", "thumbnail", "banner", "cinematic"), "16:9"),
    (("tiktok", "reel", "reels", "story", "stories", "phone", "shorts"), "9:16"),
    (("poster", "portrait"), "2:3"),
    (("logo", "icon", "avatar", "profile picture", "instagram post"), "1:1"),
]


@dataclass
class BuildResult:
    tool: Profile
    prompt: str
    assumptions: list[str] = field(default_factory=list)
    tweaks: dict[str, str] = field(default_factory=dict)

    def render(self) -> str:
        """The full reply: Final prompt, Assumptions, Tweak options."""
        lines = [f"Final prompt ({self.tool.name})", "", "```", self.prompt, "```", "", "Assumptions"]
        lines += [f"- {a}" for a in self.assumptions] or ["- None"]
        lines += ["", "Tweak options"]
        lines += [f"- {name}: {text}" for name, text in self.tweaks.items()]
        return "\n".join(lines)


def _words(text: str) -> str:
    return " " + re.sub(r"[^a-z0-9.:+ ]+", " ", text.lower()) + " "


def _has(text_words: str, phrase: str) -> bool:
    return f" {phrase} " in text_words


def detect_tool(idea: str) -> Profile:
    """Pick the best tool for an idea by counting keyword hits. Ties keep profile order."""
    text = _words(idea)
    best, best_score = PROFILES[DEFAULT_TOOL], 0
    for profile in PROFILES.values():
        score = sum(1 for kw in profile.keywords if _has(text, kw))
        if score > best_score:
            best, best_score = profile, score
    return best


def find_safeguards(idea: str) -> list[str]:
    text = _words(idea)
    found: list[str] = []
    for triggers, lines in SAFEGUARDS:
        if any(_has(text, t) for t in triggers):
            found.extend(lines)
    return found


def guess_aspect_ratio(idea: str) -> tuple[str, bool]:
    """Return (ratio, guessed). guessed=False when the idea already states one."""
    stated = re.search(r"--ar\s+(\d+:\d+)|\b(\d{1,2}:\d{1,2})\b", idea)
    if stated:
        return stated.group(1) or stated.group(2), False
    text = _words(idea)
    for words, ratio in ASPECT_HINTS:
        if any(_has(text, w) for w in words):
            return ratio, True
    return "16:9", True


def load_context(path: str | Path | None = None) -> tuple[str, str]:
    """Return (context, where it came from).

    Looks for an explicit path, then prompter_context.txt in the current folder,
    then in the user's home folder. Falls back to DEFAULT_CONTEXT.
    """
    candidates = [Path(path)] if path else [Path.cwd() / CONTEXT_FILENAME, Path.home() / CONTEXT_FILENAME]
    for candidate in candidates:
        if candidate.is_file():
            text = candidate.read_text(encoding="utf-8").strip()
            if text:
                return text, str(candidate)
    if path:
        raise FileNotFoundError(f"Context file not found or empty: {path}")
    return DEFAULT_CONTEXT, "built-in default"


def _clean_idea(idea: str) -> str:
    idea = " ".join(idea.split())
    if not idea:
        raise ValueError("The idea is empty. Type a few words about what you want.")
    return idea[0].upper() + idea[1:]


def _image_prompt(idea: str, assumptions: list[str]) -> tuple[str, dict[str, str]]:
    ratio, guessed = guess_aspect_ratio(idea)
    if guessed:
        assumptions.append(f"Aspect ratio {ratio} (guessed from the idea; change --ar if it's for somewhere else).")
    base = re.sub(r"\s*--ar\s+\d+:\d+", "", idea).rstrip(" .")
    prompt = (
        f"{base}, [style: e.g. cinematic photo], [lighting: e.g. golden hour], "
        f"[composition: e.g. low angle, 35mm], highly detailed --ar {ratio} --style raw"
    )
    assumptions.append("Fill in the [bracketed] slots, or delete them to let Midjourney choose.")
    tweaks = {
        "Shorter": f"{base} --ar {ratio}",
        "More creative": f"{base}, surreal, dreamlike, bold color --ar {ratio} --stylize 750",
        "Stricter": f"{base}, photorealistic, exact details as described, no extra objects --ar {ratio} --style raw --stylize 50",
    }
    return prompt, tweaks


def build_prompt(idea: str, tool: str | None = None, context: str | None = None) -> BuildResult:
    """Turn a rough idea into a structured prompt.

    tool: profile key or alias; auto-detected from the idea when None.
    context: the user's setup; DEFAULT_CONTEXT when None.
    """
    idea = _clean_idea(idea)
    assumptions: list[str] = []

    if tool:
        profile = get_profile(tool)
    else:
        profile = detect_tool(idea)
        assumptions.append(f"Tool: {profile.name} (auto-picked from your wording; use --tool to change).")

    if profile.kind == "image":
        prompt, tweaks = _image_prompt(idea, assumptions)
        return BuildResult(profile, prompt, assumptions, tweaks)

    if context is None:
        context = DEFAULT_CONTEXT
        assumptions.append("Context: generic default. Create prompter_context.txt to use your own setup.")

    requirements = list(profile.requirements) + find_safeguards(idea)
    if any(r.startswith("SAFETY") for r in requirements):
        assumptions.append("Safety rules were added because the idea touches money, data, secrets, or electrical work.")

    sections = [
        f"ROLE\n{ROLES[profile.kind]}",
        f"GOAL\n{idea}\nDone when: I have a working result I can use right away, and I understand how to use it.",
        f"CONTEXT\n{context}",
        "REQUIREMENTS\n" + "\n".join(f"- {r}" for r in requirements),
        f"OUTPUT FORMAT\n{profile.output_format}",
        "QUALITY CHECK\nBefore you answer, confirm:\n" + "\n".join(f"- {q}" for q in profile.quality_check),
        "If anything important is unclear, ask me up to 3 short questions first.",
    ]
    prompt = "\n\n".join(sections)

    tweaks = {
        "Shorter": f"{idea}. {profile.output_format} Keep it under 150 words.",
        "More creative": "Add to the prompt: \"Give me 3 different approaches, including one unusual one, "
                         "and say which you'd pick.\"",
        "Stricter": "Add to the prompt: \"Do not assume anything not stated. If you can't verify it, "
                    "say 'I don't know.' Follow every requirement exactly.\"",
    }
    return BuildResult(profile, prompt, assumptions, tweaks)
