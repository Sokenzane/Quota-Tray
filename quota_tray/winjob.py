"""Windows lifetime control for one command and its descendants."""
import ctypes
from ctypes import wintypes as w

_kernel = ctypes.WinDLL("kernel32", use_last_error=True)


def _api(name, result, *args):
    function = getattr(_kernel, name)
    function.restype = result
    function.argtypes = args
    return function


class _BasicLimits(ctypes.Structure):
    _fields_ = [("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
                ("flags", w.DWORD), ("min_working_set", ctypes.c_size_t),
                ("max_working_set", ctypes.c_size_t), ("active_processes", w.DWORD),
                ("affinity", ctypes.c_size_t), ("priority", w.DWORD), ("scheduling", w.DWORD)]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [("basic", _BasicLimits), ("io_counters", ctypes.c_ulonglong * 6),
                ("memory_limits_and_peaks", ctypes.c_size_t * 4)]


class _ThreadEntry(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("tid", w.DWORD), ("pid", w.DWORD),
                ("base_priority", w.LONG), ("delta_priority", w.LONG), ("flags", w.DWORD)]


_create = _api("CreateJobObjectW", w.HANDLE, w.LPVOID, w.LPCWSTR)
_configure = _api("SetInformationJobObject", w.BOOL, w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD)
_assign = _api("AssignProcessToJobObject", w.BOOL, w.HANDLE, w.HANDLE)
_snapshot = _api("CreateToolhelp32Snapshot", w.HANDLE, w.DWORD, w.DWORD)
_first = _api("Thread32First", w.BOOL, w.HANDLE, ctypes.POINTER(_ThreadEntry))
_next = _api("Thread32Next", w.BOOL, w.HANDLE, ctypes.POINTER(_ThreadEntry))
_open = _api("OpenThread", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
_resume = _api("ResumeThread", w.DWORD, w.HANDLE)
close = _api("CloseHandle", w.BOOL, w.HANDLE)


def _start(pid: int) -> None:
    """Popen closes the primary thread handle, so find that thread while still suspended."""
    snapshot = _snapshot(4, 0)  # TH32CS_SNAPTHREAD
    if snapshot == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = _ThreadEntry()
        entry.size = ctypes.sizeof(entry)
        more = _first(snapshot, ctypes.byref(entry))
        while more:
            if entry.pid == pid:
                thread = _open(2, False, entry.tid)  # THREAD_SUSPEND_RESUME
                if not thread:
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    if _resume(thread) == 0xFFFFFFFF:
                        raise ctypes.WinError(ctypes.get_last_error())
                    return
                finally:
                    close(thread)
            more = _next(snapshot, ctypes.byref(entry))
        raise OSError("Suspended process has no primary thread")
    finally:
        close(snapshot)


def attach(process) -> int:
    """Assign before running any child code, including shell commands."""
    job = _create(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        limits = _ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not _configure(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not _assign(job, int(process._handle)):
            raise ctypes.WinError(ctypes.get_last_error())
        _start(process.pid)
        return job
    except BaseException:
        close(job)
        raise
