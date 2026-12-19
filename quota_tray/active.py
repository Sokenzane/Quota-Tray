"""Which AI tool is in the foreground, so the icon can show that provider.

What is read, every couple of seconds and only in memory: the program name of the foreground
window (Windows returns its full path; only the file name is kept). For a terminal, also the
window title; for a terminal or an editor, the program names of the other running processes
(to find a CLI agent it started) and the start time of the agents found under it. Nothing is
stored or sent.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence

# Executable name -> provider key.
AGENT_EXES: Dict[str, str] = {
    "claude.exe": "claude",
    "codex.exe": "chatgpt",
    "chatgpt.exe": "chatgpt",
    "agy.exe": "gemini",
    "antigravity.exe": "gemini",
    "gemini.exe": "gemini",
}
# Programs that host CLI agents: their child processes and (for terminals) the title are checked.
TERMINALS = frozenset({
    "windowsterminal.exe", "openconsole.exe", "conhost.exe", "cmd.exe", "powershell.exe", "pwsh.exe",
    "wezterm-gui.exe", "alacritty.exe", "mintty.exe", "tabby.exe", "hyper.exe", "warp.exe",
})
EDITORS = frozenset({"code.exe", "code - insiders.exe", "cursor.exe", "windsurf.exe", "idea64.exe", "pycharm64.exe"})
# Title words -> provider key, used for terminals only (an editor's title holds file names).
TITLE_HINTS = (("claude", "claude"), ("codex", "chatgpt"), ("gemini", "gemini"), ("antigravity", "gemini"))


@dataclass(frozen=True)
class Proc:
    pid: int
    parent: int
    exe: str  # lower-case file name, e.g. "claude.exe"
    started: float = 0.0  # creation time, for "most recent" (0 if unknown)


def agent_in_tree(processes: Sequence[Proc], root: int,
                  started: Optional[Callable[[int], float]] = None) -> List[Proc]:
    """Agent processes started (directly or not) by `root`, newest first."""
    children: Dict[int, List[Proc]] = {}
    for proc in processes:
        if proc.pid != proc.parent:
            children.setdefault(proc.parent, []).append(proc)
    found, stack, seen = [], [root], {root}
    while stack:
        for child in children.get(stack.pop(), []):
            if child.pid in seen:
                continue
            seen.add(child.pid)
            stack.append(child.pid)
            if child.exe in AGENT_EXES:
                found.append(child)
    if len(found) > 1 and started is not None:  # start times only for the agents found here
        found = [Proc(p.pid, p.parent, p.exe, started(p.pid)) for p in found]
    return sorted(found, key=lambda p: p.started, reverse=True)


def title_hint(title: str) -> Optional[str]:
    lowered = title.lower()
    return next((key for word, key in TITLE_HINTS if word in lowered), None)


def classify(exe: str, title: Callable[[], str], pid: int, processes: Callable[[], Sequence[Proc]],
             started: Optional[Callable[[int], float]] = None) -> Optional[str]:
    """Provider key of the foreground tool, or None.

    An agent's own window wins; in a terminal or an editor, an agent it started is looked for
    (the title decides between several); a terminal whose title names an agent counts too.
    `title` is only called for a terminal: other windows' titles are never read.
    """
    exe = exe.lower()
    if exe in AGENT_EXES:
        return AGENT_EXES[exe]
    if exe not in TERMINALS and exe not in EDITORS:
        return None
    agents = agent_in_tree(processes(), pid, started)
    keys = [AGENT_EXES[p.exe] for p in agents]
    hint = title_hint(title()) if exe in TERMINALS else None
    if keys:
        return hint if hint in keys else keys[0]
    return hint


# ----- Windows -----

def _api():
    """user32 and kernel32 with explicit signatures (no implicit int truncation of handles on x64)."""
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetForegroundWindow.argtypes = []
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                    ctypes.POINTER(wintypes.DWORD)]
    kernel32.GetProcessTimes.restype = wintypes.BOOL
    kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    return ctypes, wintypes, user32, kernel32


PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TH32CS_SNAPPROCESS = 0x2


def _window_title(user32, ctypes, hwnd) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, length + 1)
    return buffer.value


def _exe_name(kernel32, ctypes, wintypes, pid: int) -> Optional[str]:
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        size = wintypes.DWORD(1024)
        path = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
            return None
        return path.value.rsplit("\\", 1)[-1].lower()  # the full path is dropped right away
    finally:
        kernel32.CloseHandle(handle)


def _creation_time(kernel32, ctypes, wintypes, pid: int) -> float:
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return 0.0
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
            return 0.0
        return float((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime)
    finally:
        kernel32.CloseHandle(handle)


def _processes(kernel32, ctypes, wintypes) -> List[Proc]:
    """Every process as (pid, parent, exe name), from a Toolhelp snapshot."""

    class ENTRY(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    kernel32.Process32FirstW.restype = wintypes.BOOL
    kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ENTRY)]
    kernel32.Process32NextW.restype = wintypes.BOOL
    kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ENTRY)]
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snapshot or snapshot == wintypes.HANDLE(-1).value:
        return []
    result: List[Proc] = []
    try:
        entry = ENTRY()
        entry.dwSize = ctypes.sizeof(ENTRY)
        ok = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            result.append(Proc(entry.th32ProcessID, entry.th32ParentProcessID, entry.szExeFile.lower()))
            ok = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    return result


def _windows_foreground_provider() -> Optional[str]:
    ctypes, wintypes, user32, kernel32 = _api()
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    exe = _exe_name(kernel32, ctypes, wintypes, pid.value)
    if exe is None:
        return None

    return classify(exe, lambda: _window_title(user32, ctypes, hwnd), pid.value,
                    lambda: _processes(kernel32, ctypes, wintypes),
                    lambda p: _creation_time(kernel32, ctypes, wintypes, p))


def foreground_provider() -> Optional[str]:
    """Provider key of the tool in the foreground, or None (always None outside Windows)."""
    try:
        return _windows_foreground_provider()
    except (AttributeError, OSError, ValueError, ImportError):
        return None
