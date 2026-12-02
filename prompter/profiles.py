"""Tool profiles: what each AI tool needs in a good prompt.

Each profile says which words in an idea point to that tool, and which extra
requirements and output format the prompt should include.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Profile:
    key: str
    name: str
    kind: str  # "coding", "image", "writing", "chat"
    aliases: tuple[str, ...] = ()
    keywords: tuple[str, ...] = ()
    requirements: tuple[str, ...] = ()
    output_format: str = ""
    quality_check: tuple[str, ...] = ()
    tweaks: dict[str, str] = field(default_factory=dict)


PROFILES: dict[str, Profile] = {}


def _add(profile: Profile) -> None:
    PROFILES[profile.key] = profile


_CODING_REQS = (
    "Target Windows 11 and PowerShell. Give exact commands I can paste.",
    "Explain each step in one plain sentence. I am not a programmer.",
    "Give at most 5 steps per message, then wait for me to say \"done\".",
    "List every file you create or change, with its full path.",
    "Include tests, and tell me the one command that runs them.",
    "Handle edge cases: missing files, bad input, no internet.",
    "Include undo / uninstall steps so I can remove everything cleanly.",
)

_CODING_CHECK = (
    "The code runs on Windows 11 with the commands given, with no unstated installs.",
    "Every step has a one-line plain explanation.",
    "Tests exist and pass.",
    "Undo steps are included.",
)

_add(Profile(
    key="claude-code",
    name="Claude Code",
    kind="coding",
    aliases=("claudecode", "cc"),
    keywords=("repo", "codebase", "refactor", "pull request", "commit", "bug", "fix the",
              "script", "python", "bot", "app", "build", "code", "install", "api",
              "unreal", "ue5", "blueprint", "automate"),
    requirements=_CODING_REQS + (
        "Read the existing files before changing anything. Do not rewrite working code.",
        "Make small commits with clear messages.",
    ),
    output_format="A short plan first, then the changes, then the test command and its result.",
    quality_check=_CODING_CHECK,
))

_add(Profile(
    key="chatgpt",
    name="ChatGPT",
    kind="chat",
    aliases=("gpt", "openai"),
    keywords=("brainstorm", "ideas", "explain", "plan", "compare", "summarize", "list"),
    requirements=(
        "Be direct. Lead with the answer, then the reasons.",
        "Use plain language; define any jargon in one line.",
    ),
    output_format="Short headings and bullet points. A one-line summary at the top.",
    quality_check=(
        "The answer directly meets the goal.",
        "Nothing is padded or repeated.",
    ),
))

_add(Profile(
    key="claude",
    name="Claude",
    kind="writing",
    aliases=("claude-chat", "claude.ai"),
    keywords=("write", "email", "letter", "essay", "post", "caption", "rewrite",
              "edit", "resume", "cover letter", "script for", "story", "article"),
    requirements=(
        "Voice: plain, friendly, confident. No fluff or filler phrases.",
        "Audience: state who will read this and write for them.",
        "Structure: hook, main points, clear call to action or ending.",
    ),
    output_format="The finished text first, then 2 alternative openings.",
    quality_check=(
        "It sounds like a real person, not a template.",
        "Every sentence earns its place.",
    ),
))

_add(Profile(
    key="midjourney",
    name="Midjourney",
    kind="image",
    aliases=("mj", "image", "dalle", "stable-diffusion"),
    keywords=("image", "picture", "photo", "logo", "art", "illustration", "render",
              "wallpaper", "thumbnail", "poster", "drawing", "portrait"),
    requirements=(
        "Subject: who/what, doing what, where.",
        "Style: medium and art style (e.g. cinematic photo, watercolor, 3D render).",
        "Lighting: e.g. golden hour, soft studio light, neon rim light.",
        "Composition: camera angle, framing, lens (e.g. low angle, close-up, 35mm).",
    ),
    output_format="One line of comma-separated descriptors ending with parameters.",
    quality_check=(
        "Subject, style, lighting, and composition are all present.",
        "Aspect ratio matches where the image will be used.",
    ),
))

_add(Profile(
    key="research",
    name="Research (ChatGPT / Claude / Perplexity)",
    kind="chat",
    aliases=("perplexity", "facts"),
    keywords=("research", "is it true", "fact check", "fact-check", "source", "sources",
              "study", "studies", "statistics", "how much does", "price of", "pricing",
              "law", "legal", "regulation", "code requirement", "nec"),
    requirements=(
        "Cite a source for every factual claim, with a link.",
        "If you can't verify it, say \"I don't know.\"",
        "Separate what is confirmed from what is opinion or estimate.",
    ),
    output_format="Answer in 3 sentences, then a bullet list of claims with sources.",
    quality_check=(
        "Every claim has a source or is marked unverified.",
        "Nothing is invented to fill a gap.",
    ),
))


def get_profile(name: str) -> Profile:
    """Look up a profile by key or alias (case-insensitive). Raises KeyError."""
    wanted = name.strip().lower()
    for profile in PROFILES.values():
        if wanted == profile.key or wanted in profile.aliases:
            return profile
    raise KeyError(name)
