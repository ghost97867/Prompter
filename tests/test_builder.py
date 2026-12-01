import pytest

from prompter import build_prompt, detect_tool, get_profile
from prompter.builder import DEFAULT_CONTEXT, find_safeguards, guess_aspect_ratio, load_context

SECTIONS = ["ROLE", "GOAL", "Done when:", "CONTEXT", "REQUIREMENTS", "OUTPUT FORMAT", "QUALITY CHECK"]


@pytest.mark.parametrize("idea,expected", [
    ("python trading bot that uses moving averages", "claude-code"),
    ("fix the bug in my UE5 blueprint", "claude-code"),
    ("logo for my electrical business", "midjourney"),
    ("cyberpunk wallpaper of San Antonio at night", "midjourney"),
    ("write a cover letter for an apprentice job", "claude"),
    ("fact check this claim about solar panel pricing", "research"),
    ("brainstorm ideas for a weekend", "chatgpt"),
    ("something vague", "chatgpt"),
])
def test_detect_tool(idea, expected):
    assert detect_tool(idea).key == expected


def test_aliases_and_unknown_tool():
    assert get_profile("MJ").key == "midjourney"
    assert get_profile("cc").key == "claude-code"
    with pytest.raises(KeyError):
        get_profile("notatool")


def test_text_prompt_has_every_section():
    result = build_prompt("explain how compound interest works", tool="chatgpt")
    for section in SECTIONS:
        assert section in result.prompt
    assert DEFAULT_CONTEXT in result.prompt
    assert set(result.tweaks) == {"Shorter", "More creative", "Stricter"}


def test_coding_prompt_has_windows_and_undo_rules():
    result = build_prompt("python script to rename my photos", tool="claude-code")
    assert "PowerShell" in result.prompt
    assert "undo" in result.prompt.lower()
    assert "at most 5 steps" in result.prompt


def test_trading_idea_gets_safeguards_not_refused():
    result = build_prompt("crypto trading bot that buys the dip")
    assert "Paper trading" in result.prompt
    assert "kill switch" in result.prompt
    assert "API keys" in result.prompt
    assert any("Safety rules" in a for a in result.assumptions)


def test_safe_idea_gets_no_safeguards():
    assert find_safeguards("write a birthday message for my mom") == []
    # "options" and "format" are common words and must not trigger safety rules.
    assert find_safeguards("give me options for the output format") == []


def test_research_prompt_says_i_dont_know():
    result = build_prompt("is it true that 3070 can run 70B models", tool="research")
    assert "I don't know." in result.prompt


def test_custom_context_is_used():
    result = build_prompt("plan my week", tool="chatgpt", context="I work 6am-3pm.")
    assert "I work 6am-3pm." in result.prompt
    assert DEFAULT_CONTEXT not in result.prompt


def test_image_prompt_uses_ar_and_style():
    result = build_prompt("tiktok background of a lightning storm", tool="midjourney")
    assert "--ar 9:16" in result.prompt
    assert "--style raw" in result.prompt
    assert any("Aspect ratio" in a for a in result.assumptions)


def test_image_prompt_keeps_stated_ratio():
    assert guess_aspect_ratio("a castle --ar 21:9") == ("21:9", False)
    result = build_prompt("a castle --ar 21:9", tool="mj")
    assert "--ar 21:9" in result.prompt
    assert result.prompt.count("--ar") == 1


def test_empty_idea_raises():
    with pytest.raises(ValueError):
        build_prompt("   ")


def test_render_has_reply_format():
    text = build_prompt("plan my week", tool="chatgpt").render()
    assert text.index("Final prompt") < text.index("Assumptions") < text.index("Tweak options")
    assert "```" in text


def test_load_context(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path / "nohome"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "nohome"))
    assert load_context() == (DEFAULT_CONTEXT, "built-in default")
    (tmp_path / "prompter_context.txt").write_text("RTX 3070 PC\n", encoding="utf-8")
    text, source = load_context()
    assert text == "RTX 3070 PC"
    with pytest.raises(FileNotFoundError):
        load_context(tmp_path / "missing.txt")
