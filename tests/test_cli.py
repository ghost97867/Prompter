from prompter import cli


def test_cli_prints_prompt(capsys):
    assert cli.main(["logo", "for", "my", "shop", "--tool", "mj"]) == 0
    out = capsys.readouterr().out
    assert "Final prompt (Midjourney)" in out
    assert "--ar 1:1" in out


def test_cli_list_tools(capsys):
    assert cli.main(["--list-tools"]) == 0
    out = capsys.readouterr().out
    for key in ("claude-code", "chatgpt", "claude", "midjourney", "research"):
        assert key in out


def test_cli_unknown_tool(capsys):
    assert cli.main(["hi", "--tool", "nope"]) == 2
    assert "unknown tool" in capsys.readouterr().err


def test_cli_asks_when_no_idea(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "")
    assert cli.main([]) == 2
    monkeypatch.setattr("builtins.input", lambda _: "plan my week")
    assert cli.main([]) == 0
    assert "Final prompt" in capsys.readouterr().out


def test_cli_context_file(tmp_path, capsys):
    ctx = tmp_path / "ctx.txt"
    ctx.write_text("I have an RTX 3070.", encoding="utf-8")
    assert cli.main(["plan", "my", "week", "-c", str(ctx)]) == 0
    out = capsys.readouterr().out
    assert "I have an RTX 3070." in out
    assert "Context loaded from" in out
    assert cli.main(["plan", "-c", str(tmp_path / "missing.txt")]) == 2


def test_cli_copy_falls_back(monkeypatch, capsys):
    monkeypatch.setattr(cli, "copy_to_clipboard", lambda text: False)
    assert cli.main(["plan", "my", "week", "--copy"]) == 0
    assert "Could not copy" in capsys.readouterr().out
