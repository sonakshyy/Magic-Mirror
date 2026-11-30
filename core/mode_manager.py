"""
core/mode_manager.py — Controls the application mode and enforces mode-based
                        intent/command gating.
"""
import logging
from core.config import Mode, Intent
from core.event_bus import bus

logger = logging.getLogger(__name__)


# ── Per-mode allowed intents ──────────────────────────────────────────────────
_ALLOWED_INTENTS: dict[str, set[str]] = {
    Mode.IDLE:      {Intent.WAKE},
    Mode.NORMAL:    {Intent.WAKE, Intent.GENERAL, Intent.REALTIME,
                     Intent.COMMAND, Intent.EXIT},
    Mode.GAME:      {Intent.WAKE, Intent.GENERAL, Intent.COMMAND, Intent.EXIT},
    Mode.PHOTO:     {Intent.WAKE, Intent.COMMAND, Intent.EXIT},
    Mode.INVISIBLE: {Intent.WAKE, Intent.COMMAND, Intent.EXIT},
    Mode.FUTURE:    {Intent.COMMAND, Intent.EXIT},
}

# ── Per-mode allowed command keywords ────────────────────────────────────────
_ALLOWED_CMDS: dict[str, list[str]] = {
    Mode.IDLE: [],
    Mode.NORMAL: [
        "open game", "play game", "khelo", "games",
        "photobooth", "photo", "click",
        "invisible", "andar",
        "future", "sheesha", "bolta hai",
        "exit", "bye", "goodbye", "band karo",
    ],
    Mode.GAME: [
        "never have i ever", "kabhi nahi",
        "truth or dare", "sach ya jhooth",
        "diss battle", "diss",
        "antakshari",
        "exit game", "game band", "go back", "wapas",
        "exit", "bye",
    ],
    Mode.PHOTO: [
        "take photo", "click", "photo lo", "selfie", "capture",
        "change filter", "next filter", "filter change", "filter badlo",
        "next wala", "agla filter", "agle filter",
        "previous filter", "pichla filter", "filter pichle",
        "peeche wala", "filter wapas", "prev filter", "pichle wala filter",
        "filter", "template", "temp",   # covers "filter 2", "filter teen" etc.
        "go back", "wapas", "exit",
    ],
    Mode.INVISIBLE: [
        "go back", "wapas", "visible", "exit",
    ],
    Mode.FUTURE: [
        "yes", "no", "haan", "nahi", "ready",
        "go back", "wapas", "exit",
    ],
}


class ModeManager:
    """Singleton-style manager — create once and share."""

    def __init__(self):
        self._mode = Mode.IDLE

    # ── Public API ────────────────────────────────────────────────────────────

    @property
    def mode(self) -> str:
        return self._mode

    def set_mode(self, new_mode: str):
        if new_mode not in vars(Mode).values():
            logger.warning("Unknown mode: %s", new_mode)
            return
        if new_mode != self._mode:
            logger.info("Mode: %s → %s", self._mode, new_mode)
            self._mode = new_mode
            bus.mode_changed.emit(new_mode)

    def is_intent_allowed(self, intent: str) -> bool:
        allowed = _ALLOWED_INTENTS.get(self._mode, set())
        return intent in allowed

    def is_command_allowed(self, text: str) -> bool:
        keywords = _ALLOWED_CMDS.get(self._mode, [])
        t = text.lower()
        return any(kw in t for kw in keywords)

    def reset(self):
        self.set_mode(Mode.IDLE)