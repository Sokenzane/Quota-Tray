from quota_tray.active import Proc, agent_in_tree, classify, foreground_provider, title_hint

TREE = [
    Proc(10, 1, "windowsterminal.exe"),
    Proc(11, 10, "openconsole.exe"),
    Proc(12, 10, "pwsh.exe"),
    Proc(13, 12, "claude.exe", started=100),
    Proc(14, 10, "pwsh.exe"),
    Proc(15, 14, "codex.exe", started=200),
    Proc(20, 1, "code.exe"),
    Proc(21, 20, "node.exe"),
    Proc(22, 21, "agy.exe", started=50),
    Proc(30, 1, "explorer.exe"),
    Proc(40, 40, "loop.exe"),  # a process that is its own parent must not loop forever
]


def processes():
    return TREE


def test_agent_window_is_recognised_directly():
    assert classify("Claude.exe", lambda: "Claude", 99, processes) == "claude"
    assert classify("ChatGPT.exe", lambda: "", 99, processes) == "chatgpt"
    assert classify("Antigravity.exe", lambda: "", 99, processes) == "gemini"


def test_unrelated_programs_are_ignored():
    assert classify("explorer.exe", lambda: "claude notes", 30, processes) is None
    assert classify("brave.exe", lambda: "Claude - Brave", 1, processes) is None


def test_terminal_running_agents_newest_first_unless_the_title_says_otherwise():
    assert [p.exe for p in agent_in_tree(TREE, 10)] == ["codex.exe", "claude.exe"]
    assert classify("WindowsTerminal.exe", lambda: "pwsh", 10, processes) == "chatgpt"  # newest
    assert classify("WindowsTerminal.exe", lambda: "✳ Claude Code", 10, processes) == "claude"  # the title decides


def test_editor_running_an_agent():
    assert classify("Code.exe", lambda: "claude_reader.py - Quota-Tray", 20, processes) == "gemini"  # title ignored


def test_terminal_title_alone():
    assert classify("pwsh.exe", lambda: "Gemini CLI", 999, processes) == "gemini"
    assert classify("pwsh.exe", lambda: "E:\\Projects", 999, processes) is None


def test_title_hints_and_loops():
    assert title_hint("codex - my repo") == "chatgpt" and title_hint("nothing") is None
    assert agent_in_tree(TREE, 40) == []


def test_foreground_detection_never_raises(monkeypatch):
    from quota_tray import active

    def broken():
        raise OSError("no window station")

    monkeypatch.setattr(active, "_windows_foreground_provider", broken)
    assert foreground_provider() is None
    monkeypatch.setattr(active, "_windows_foreground_provider", lambda: "claude")
    assert foreground_provider() == "claude"


def test_titles_of_non_terminals_are_never_read():
    def title():
        raise AssertionError("the title must not be read")

    assert classify("Brave.exe", title, 1, processes) is None
    assert classify("Code.exe", title, 20, processes) == "gemini"
    assert classify("Claude.exe", title, 99, processes) == "claude"


def test_start_times_only_for_agents_under_the_window():
    asked = []

    def started(pid):
        asked.append(pid)
        return {13: 100, 15: 200}[pid]

    tree = [Proc(p.pid, p.parent, p.exe) for p in TREE]  # no times known yet
    assert [p.pid for p in agent_in_tree(tree, 10, started)] == [15, 13]
    assert sorted(asked) == [13, 15]  # never 22, the editor's agent
