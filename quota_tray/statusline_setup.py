"""Connects the status line hook to Claude Code (the `statusLine` entry of its settings.json)."""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from . import launcher, paths
from .i18n import t

FREE = "free"  # no status line yet (or an older Quota-Tray one to replace)
CONNECTED = "connected"  # already set to this app
OTHER = "other"  # the user has their own status line command
UNSUPPORTED = "unsupported"  # a status line that is not a command
INVALID = "invalid"  # settings.json is not valid JSON

BACKUP_NAME = "settings.json.bak-quota-tray"


@dataclass
class Plan:
    path: Path
    settings: dict
    existing: Optional[dict]
    ours: dict
    status: str
    raw: Optional[bytes] = None  # settings.json exactly as read (None: no file)
    profile: Optional[str] = None  # Claude Code profile (None: the default ~/.claude)
    kept_chain: Optional[str] = None  # command chained by the older Quota-Tray hook being replaced


def is_ours(command: str) -> bool:
    """True for a status line command that runs Quota-Tray (this copy or an older one)."""
    lowered = command.lower().replace("\\", "/")
    if "--statusline" not in lowered:
        return False
    return "quotatray.exe" in lowered or ("quota" in lowered and "run.pyw" in lowered)


def command_profile(command: str) -> Optional[str]:
    """Profile id written in a Quota-Tray hook command (None: the default profile)."""
    match = re.search(r"--profile\s+([0-9a-f]{6,64})\b", command)
    return match.group(1) if match else None


def _write_atomic(path: Path, text: str) -> None:
    """Publish a complete chained command in a single rename."""
    handle, temp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


def _read_raw(path: Path) -> Optional[bytes]:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def inspect(path: Optional[Path] = None) -> Plan:
    """Reads Claude Code's settings and decides what connecting would do."""
    path = path or paths.claude_settings_file()
    profile = paths.claude_profile(path)
    _check_recovery(path, profile)
    args = ("--statusline", "--profile", profile) if profile else ("--statusline",)
    ours = {"type": "command", "command": launcher.command_string(*args)}
    try:
        raw = _read_raw(path)
    except OSError:
        return Plan(path, {}, None, ours, INVALID, profile=profile)
    settings: dict = {}
    if raw is not None:
        try:
            loaded = json.loads(raw.decode("utf-8"))
        except ValueError:
            return Plan(path, {}, None, ours, INVALID, raw, profile)
        if not isinstance(loaded, dict):
            return Plan(path, {}, None, ours, INVALID, raw, profile)
        settings = loaded
    existing = settings.get("statusLine")
    if not existing:
        return Plan(path, settings, None, ours, FREE, raw, profile)
    command = existing.get("command") if isinstance(existing, dict) else None
    if not isinstance(command, str) or existing.get("type") != "command":
        return Plan(path, settings, existing, ours, UNSUPPORTED, raw, profile)
    if command == ours["command"]:
        return Plan(path, settings, existing, ours, CONNECTED, raw, profile)
    if is_ours(command):  # an older Quota-Tray hook (moved, or another version): replaced
        kept = _read_chain(command_profile(command))  # raises ChainUnreadable: then nothing is done
        return Plan(path, settings, existing, ours, FREE, raw, profile, kept)
    return Plan(path, settings, existing, ours, OTHER, raw, profile)


class SettingsChanged(Exception):
    """The approved settings changed or another connection is in progress."""


class RecoveryRequired(OSError):
    """Stop until the user has reviewed an interrupted or conflicting connection."""


def _check_recovery(path: Path, profile: Optional[str]) -> None:
    try:
        paths.chain_pending(profile).stat()
    except FileNotFoundError:
        pass
    else:
        raise RecoveryRequired(paths.chain_pending(profile))
    try:
        prefix = path.name.lower() + ".quota-tray-old"
        for entry in path.parent.iterdir():
            if entry.name.lower().startswith(prefix):
                raise RecoveryRequired(entry)
    except FileNotFoundError:
        return


class ChainUnreadable(OSError):
    """A saved chained command exists but cannot be read: nothing is changed."""


def _read_chain(profile: Optional[str]) -> Optional[str]:
    """This profile's saved command, None if there is none. Raises ChainUnreadable if it exists
    but cannot be read (it is then never removed or replaced by mistake)."""
    try:
        command = paths.chain_file(profile).read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        raise ChainUnreadable(str(error)) from error
    return command if command and not is_ours(command) else None


def _set_chain(profile: Optional[str], command: Optional[str]) -> None:
    """Saves the user's previous status line command for one profile, or removes it (None)."""
    target = paths.chain_file(profile)
    if command is None:
        try:
            target.unlink()
        except FileNotFoundError:
            pass
        return
    paths.data_dir().mkdir(parents=True, exist_ok=True)
    _write_atomic(target, command)


def _backup_once(path: Path, raw: Optional[bytes]) -> None:
    """Saves the user's original settings once; an existing backup is never replaced.

    The copy is written in full to a temporary file first, then put in place in one step that
    fails if a backup already exists, so there is never a half-written backup."""
    if raw is None:
        return
    target = path.with_name(BACKUP_NAME)
    if target.exists():
        return
    handle, temp = tempfile.mkstemp(dir=str(path.parent), prefix=BACKUP_NAME + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        if os.name == "nt":
            os.rename(temp, target)  # refuses to replace an existing file on Windows
        else:
            os.link(temp, target)  # refuses to replace an existing file
            os.unlink(temp)
    except FileExistsError:
        pass
    finally:
        try:
            os.unlink(temp)
        except OSError:
            pass


class _ConnectLock:
    """Only one Quota-Tray process changes settings.json at a time (the tray and the command line)."""

    def __init__(self) -> None:
        self._handle = None

    def __enter__(self) -> "_ConnectLock":
        paths.data_dir().mkdir(parents=True, exist_ok=True)
        handle = open(paths.data_dir() / "connect.lock", "a+")
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            raise SettingsChanged("another connection is in progress")
        self._handle = handle
        return self

    def __exit__(self, *_exc) -> None:
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        handle.close()


def _unchanged(plan: Plan) -> bool:
    """settings.json still holds exactly the bytes the user agreed to change."""
    try:
        return _read_raw(plan.path) == plan.raw
    except OSError:
        return False


def _recovery_name(path: Path) -> Path:
    return path.with_name(path.name + ".quota-tray-old-" + uuid.uuid4().hex)


def _replace_windows(source: Path, target: Path, backup: Path) -> None:
    """Replace the target while retaining the actual file displaced by this operation."""
    import ctypes
    from ctypes import wintypes

    replace = ctypes.WinDLL("kernel32", use_last_error=True).ReplaceFileW
    replace.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                        wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p)
    replace.restype = wintypes.BOOL
    if not replace(str(target), str(source), str(backup), 0, None, None):
        raise ctypes.WinError(ctypes.get_last_error())


def _install(source: Path, target: Path, backup: Optional[Path]) -> None:
    if backup is None:  # no settings yet: never overwrite a file that has just appeared
        if os.name == "nt":
            os.rename(source, target)
        else:
            os.link(source, target)
    elif os.name == "nt":
        _replace_windows(source, target, backup)
    else:  # development only
        os.replace(source, target)


def _discard_verified(path: Path, expected: bytes) -> None:
    """Check and retire our own Windows recovery copy through the same exclusive handle."""
    import ctypes
    import msvcrt
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    create.restype = wintypes.HANDLE
    dispose = kernel.SetFileInformationByHandle
    dispose.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    dispose.restype = wintypes.BOOL
    handle = create(str(path), 0x80010000, 0, None, 3, 0, None)  # GENERIC_READ | DELETE, OPEN_EXISTING
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except OSError:
        kernel.CloseHandle(wintypes.HANDLE(handle))
        raise
    with os.fdopen(fd, "rb") as stream:
        if stream.read() != expected:
            raise RecoveryRequired(path)
        remove = wintypes.BOOL(True)
        if not dispose(handle, 4, ctypes.byref(remove), ctypes.sizeof(remove)):  # FileDispositionInfo
            raise ctypes.WinError(ctypes.get_last_error())


def _swap(plan: Plan, content: bytes) -> Optional[Path]:
    """Return the displaced file for cleanup only after verifying the installation."""
    path = plan.path
    backup = _recovery_name(path) if plan.raw is not None else None
    handle, temp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        if not _unchanged(plan):
            raise SettingsChanged(str(path))
        try:
            _install(Path(temp), path, backup)
        except FileExistsError as error:
            raise SettingsChanged(str(path)) from error
        except OSError as error:
            # ReplaceFile can fail after moving the original to its backup name.
            if not _unchanged(plan):
                raise RecoveryRequired(path.parent) from error
            raise
    finally:
        try:
            os.unlink(temp)
        except OSError:
            pass

    if os.name != "nt":
        backup = None
    try:
        if _read_raw(path) != content:
            raise RecoveryRequired(path.parent)
        if backup is not None and backup.read_bytes() != plan.raw:
            # Never restore over a later edit. Even the rollback captures the version it
            # replaces, in case another writer wins the race after this last check.
            if _read_raw(path) != content:
                raise RecoveryRequired(backup)
            displaced = _recovery_name(path)
            _replace_windows(backup, path, displaced)
            _discard_verified(displaced, content)
            raise SettingsChanged(str(path))
    except OSError as error:
        raise RecoveryRequired(path.parent) from error
    return backup


def apply(plan: Plan, chain: bool = False) -> Optional[Path]:
    """Install the approved hook. Return any recovery copy left after a successful install."""
    if plan.status == OTHER and not chain:
        raise ValueError("a status line already exists: chain it or leave it")
    if plan.status not in (FREE, OTHER):
        raise ValueError("nothing to apply for status " + plan.status)
    if plan.status == OTHER:
        keep = plan.existing["command"]  # type: ignore[index]
    else:
        keep = plan.kept_chain if chain else None
    settings = dict(plan.settings)
    settings["statusLine"] = plan.ours
    content = (json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    with _ConnectLock():
        _check_recovery(plan.path, plan.profile)
        if not _unchanged(plan):
            raise SettingsChanged(str(plan.path))
        _read_chain(plan.profile)  # fail before making any backup if the destination is unreadable
        plan.path.parent.mkdir(parents=True, exist_ok=True)
        _backup_once(plan.path, plan.raw)
        # A crash at any point between installation and saving the approved command must
        # leave forwarding disabled. Never roll a stale command back over an installed hook.
        pending = paths.chain_pending(plan.profile)
        pending.touch(exist_ok=False)
        try:
            backup = _swap(plan, content)
        except RecoveryRequired:
            raise
        except (SettingsChanged, OSError):
            try:
                pending.unlink()
            except OSError as error:
                raise RecoveryRequired(pending) from error
            raise
        try:
            _set_chain(plan.profile, keep)
            if _read_raw(plan.path) != content:
                raise RecoveryRequired(plan.path)
            pending.unlink()
        except OSError as error:
            raise RecoveryRequired(pending) from error
        if backup is not None:
            try:
                _discard_verified(backup, plan.raw)
            except OSError:
                return backup
    return None


_connecting = threading.Lock()


def connect(ask: Callable[[str], bool], tell: Callable[[str], None]) -> bool:
    """Interactive flow used by the tray menu. Returns True if the settings were changed.

    Only one connection runs at a time; a second click while a dialog is open does nothing.
    """
    if not _connecting.acquire(blocking=False):
        return False
    try:
        return _connect(ask, tell)
    finally:
        _connecting.release()


def _connect(ask: Callable[[str], bool], tell: Callable[[str], None]) -> bool:
    try:
        plan = inspect()
    except RecoveryRequired as error:
        tell(t("connect.recovery", path=error))
        return False
    except OSError:
        tell(t("connect.failed"))
        return False
    if plan.status == INVALID:
        tell(t("connect.invalid", path=plan.path))
    elif plan.status == CONNECTED:
        tell(t("connect.already"))
    elif plan.status == UNSUPPORTED:
        tell(t("connect.unsupported"))
    else:
        chain = plan.status == OTHER
        if not ask(t("connect.ask_chain" if chain else "connect.ask_new")):
            return False
        if plan.kept_chain:  # replacing an older Quota-Tray hook that ran another status line
            chain = ask(t("connect.ask_keep_chain", command=plan.kept_chain))
        try:
            leftover = apply(plan, chain)
        except RecoveryRequired as error:
            tell(t("connect.recovery", path=error))
            return False
        except SettingsChanged:
            tell(t("connect.changed"))
            return False
        except OSError:
            tell(t("connect.failed"))
            return False
        tell(t("connect.done") + ("\n" + t("connect.leftover", path=leftover) if leftover else ""))
        return True
    return False


def run_cli(do_apply: bool, chain: bool, drop_chain: bool = False) -> int:
    """`--install-statusline`: shows the plan, and applies it with --apply."""
    try:
        plan = inspect()
    except RecoveryRequired as error:
        print(t("connect.recovery", path=error))
        return 1
    except OSError:
        print(t("connect.failed"))
        return 1
    print(t("setup.settings_file", path=plan.path))
    if plan.status == INVALID:
        print(t("connect.invalid", path=plan.path))
        return 1
    print(t("setup.wanted"))
    print(json.dumps(plan.ours, indent=2, ensure_ascii=False))
    if plan.existing:
        print(t("setup.existing"))
        print(json.dumps(plan.existing, indent=2, ensure_ascii=False))
    if plan.status == CONNECTED:
        print(t("connect.already"))
        return 0
    if plan.status == UNSUPPORTED:
        print(t("connect.unsupported"))
        return 1
    if not do_apply:
        print(t("setup.dry_run"))
        return 0
    if plan.status == OTHER and not chain:
        print(t("setup.exists_no_chain"))
        return 1
    if plan.kept_chain and not chain and not drop_chain:
        print(t("setup.drops_chain", command=plan.kept_chain))
        return 1
    try:
        leftover = apply(plan, chain)
    except SettingsChanged:
        print(t("connect.changed"))
        return 1
    except RecoveryRequired as error:
        print(t("connect.recovery", path=error))
        return 1
    except OSError:
        print(t("connect.failed"))
        return 1
    print(t("setup.done"))
    if leftover:
        print(t("connect.leftover", path=leftover))
    return 0
