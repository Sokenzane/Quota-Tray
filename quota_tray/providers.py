"""The supported providers: name, colour, logo and how to read their quota.

To add a provider: write a reader that returns a ProviderData, add a Provider entry below,
its mark to assets/providers (then run tools/make_provider_masks.py) and its no-data hint to
i18n.py ("detail.no_data_<key>").
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from . import paths
from .claude_reader import read_newest
from .codex_reader import read_codex
from .gemini_reader import GeminiReader
from .model import CHATGPT, CLAUDE, GEMINI, ProviderData


@dataclass(frozen=True)
class Provider:
    key: str
    name: str
    color: Tuple[int, int, int, int]
    usage_url: Optional[str] = None  # official usage page, opened from the details window


PROVIDERS: Tuple[Provider, ...] = (
    Provider("claude", CLAUDE, (217, 119, 87, 255), "https://claude.ai/settings/usage"),
    Provider("chatgpt", CHATGPT, (32, 186, 146, 255), "https://chatgpt.com/codex/settings/usage"),
    Provider("gemini", GEMINI, (78, 141, 245, 255)),  # quota only shown inside Antigravity: no web page
)
KEYS = tuple(p.key for p in PROVIDERS)
FALLBACK_COLOR = (154, 161, 171, 255)


def by_key(key: str) -> Provider:
    return next((p for p in PROVIDERS if p.key == key), Provider(key, key.title(), FALLBACK_COLOR))


def move_first(order: List[str], key: str) -> List[str]:
    """The order with `key` moved to the front."""
    return [key] + [k for k in order if k != key]


def color_of(key: str) -> Tuple[int, int, int, int]:
    return by_key(key).color


def real_readers() -> List[Callable[[], ProviderData]]:
    """One reader per provider, in the PROVIDERS order."""
    return [
        lambda: read_newest(paths.claude_files()),
        lambda: read_codex(paths.codex_sessions_dir()),
        GeminiReader(background=True),
    ]
