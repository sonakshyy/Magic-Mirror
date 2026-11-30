"""
core/intent_classifier.py

Level 1 — pure keyword matching (instant, no network):
    WAKE     → hello/hey/hi + assistant name  (fuzzy-tolerant, see below)
    EXIT     → bye / band karo / shutdown
    COMMAND  → feature-open phrases (games, photo, invisible, future, back)

Level 2 — Groq single-token classifier (only when L1 returns nothing):
    Asks Groq: is this REALTIME (needs live data) or GENERAL (LLM knowledge)?

Level 3 is handled inside pipeline.py (search → Groq or direct Groq).

── Wake-word fuzzy matching ────────────────────────────────────────────────────
STT (Google Speech) frequently mishears wake words:
    "Sweety" → sweetie, sweetyy, sweite …
    "Smarty" → smartey, samrty, smart …

The public function `fuzzy_wake_match(text)` is imported by both this module
and voice/wake_word.py so both detection paths share the same logic.

Algorithm (threshold=0.75, len-guard):
  1. Exact WAKE_TRIGGERS check first (preserves Devanagari triggers).
  2. Token-level fuzzy check using difflib.SequenceMatcher:
       – Only tokens at position 0–2 (first word or after a greeting).
       – len(token) >= len(target_name)   ← guards against "smart" ≠ "smarty".
       – similarity ratio >= 0.75.
  3. Returns (persona_key, trailing_query) or None.
     trailing_query is everything after the matched wake token (stripped).

Payload encoding:
  plain wake  → "sweety"
  wake+query  → "sweety|what is the weather"   (pipe separator, parsed by pipeline)
"""
from __future__ import annotations

import difflib
import logging
import re

from core.config import Intent, WAKE_TRIGGERS

logger = logging.getLogger(__name__)

# ── Fuzzy wake-word config ────────────────────────────────────────────────────
# Minimum SequenceMatcher ratio to accept a STT mishearing as a wake word.
# 0.75 accepts: sweetie(0.77), samrty(0.83), smartey(0.92)
# 0.75 rejects: sweate(0.67), sweater(0.62), party(0.73), smart**(0.91 but
#               len-guarded out because len("smart")=5 < len("smarty")=6).
_FUZZY_THRESHOLD = 0.75

# Canonical name → persona key (must match keys in WAKE_TRIGGERS / VOICES)
_WAKE_TARGETS: dict[str, str] = {"smarty": "smarty", "sweety": "sweety"}

# Words that precede the wake name and should be skipped during matching
_GREETING_WORDS = {"hello", "hey", "hi", "helo", "aye"}

# ── L1 : Exit ─────────────────────────────────────────────────────────────────
_EXIT = [
    "exit", "quit", "bye bye", "goodbye", "alvida",
    "band karo", "band kar", "shut down", "shutdown", "close mirror",
]

# ── L1 : Commands — broad, tolerant keyword lists ────────────────────────────
# Each entry is a tuple: (list_of_keywords, command_tag)
# The pipeline uses command_tag to decide what to open.
_CMD_MAP: list[tuple[list[str], str]] = [
    # ── Feature screens ───────────────────────────────────────────────────────
    (
        ["game", "games", "khelo", "play game", "khelna"],
        "open_games",
    ),
    (
        ["photo", "photobooth", "selfie", "camera", "click", "tasveer"],
        "open_photo",
    ),
    (
        ["invisible", "chhup", "hide mirror", "andar jao", "band ho jao"],
        "open_invisible",
    ),
    (
        ["future", "sheesha", "bhavishya", "kismat", "bolta hai", "fate"],
        "open_future",
    ),
    # ── In-game selections ────────────────────────────────────────────────────

    (["never have i ever", "kabhi nahi"],              "game:never_have_i_ever"),
    (["truth or dare", "sach ya jhooth"],              "game:truth_or_dare"),
    (["diss battle", "diss"],                          "game:diss_battle"),
    (["antakshari"],                                   "game:antakshari"),
    # ── Navigation ────────────────────────────────────────────────────────────
    (
        ["go back", "wapas", "back", "exit game", "game band",
         "ghar jao", "main screen", "home"],
        "go_back",
    ),
    (
        ["visible", "become visible", "dikhao", "show mirror"],
        "become_visible",
    ),
    (
        ["take photo", "photo lo", "click photo", "capture"],
        "capture_photo",
    ),
    (
        ["change filter", "next filter", "agle filter", "filter change",
         "filter badlo", "next wala", "agla filter"],
        "filter_next",
    ),
    (
        ["previous filter", "pichla filter", "filter pichle", "peeche wala",
         "filter wapas", "prev filter", "pichle wala filter"],
        "filter_prev",
    ),
]

# ── Word → digit map for filter number commands ───────────────────────────────
_WORD_TO_NUM: dict[str, int] = {
    "1": 1, "one": 1, "ek": 1, "pehla": 1, "pahla": 1, "first": 1,
    "2": 2, "two": 2, "do": 2, "dusra": 2, "doosra": 2, "second": 2,
    "3": 3, "three": 3, "teen": 3, "teesra": 3, "third": 3,
    "4": 4, "four": 4, "chaar": 4, "char": 4, "chautha": 4, "fourth": 4,
    "5": 5, "five": 5, "paanch": 5, "panch": 5, "paanchwa": 5, "fifth": 5,
    "6": 6, "six": 6, "chhe": 6, "chhatha": 6, "sixth": 6,
    "7": 7, "seven": 7, "saat": 7, "saatwa": 7, "seventh": 7,
    "8": 8, "eight": 8, "aath": 8, "aathwa": 8, "eighth": 8,
    "9": 9, "nine": 9, "nau": 9, "nauwa": 9, "ninth": 9,
    "10": 10, "ten": 10, "das": 10, "daswa": 10, "tenth": 10,
}

# Trigger phrases that indicate a filter-number command
_FILTER_NUM_TRIGGERS = [
    "filter", "template", "temp", "filter number", "filter no",
    "wala filter", "number filter",
]


def _extract_filter_number(text: str) -> int | None:
    """
    Return a 1-based filter number if text contains a filter-number intent.
    Examples: "filter 3", "filter teen", "teesra filter", "temp 2"
    Returns None if no number found.
    """
    t = text.strip().lower()
    has_trigger = any(tr in t for tr in _FILTER_NUM_TRIGGERS)
    if not has_trigger:
        return None
    for word, num in _WORD_TO_NUM.items():
        if word in t.split():
            return num
    return None


_CLASSIFY_PROMPT = """\
You are a query classifier for a smart mirror assistant.
Classify the user's query into exactly one of these two categories:

REALTIME — the answer requires current/live information that changes day to day:
  examples: latest movies, today's news, current weather, live cricket score,
            new song releases, trending topics, recent events, stock prices,
            who won the match, what happened today, new web series, etc.

GENERAL — the answer comes from stable knowledge that doesn't change:
  examples: how to make tea, what is python, explain gravity, tell me a joke,
            history questions, recipe, definitions, how-to, general advice, etc.

User query: "{query}"

Reply with exactly one word — either REALTIME or GENERAL. Nothing else."""


# ═════════════════════════════════════════════════════════════════════════════
# Public fuzzy wake-word matcher  (shared with voice/wake_word.py)
# ═════════════════════════════════════════════════════════════════════════════

def fuzzy_wake_match(text: str) -> tuple[str, str] | None:
    """
    Return (persona_key, trailing_query) if a wake word is detected, else None.

    'trailing_query' is the text that follows the wake portion — this is
    forwarded by the pipeline as an inline question so the user can ask
    "Sweety, what's the weather?" in one breath.

    Detection order:
      1. Exact WAKE_TRIGGERS (handles Devanagari + known Latin prefixes).
      2. Fuzzy token-level match (handles STT mishearings).
    """
    t = text.strip().lower()
    if not t:
        return None

    # ── Pass 1: Exact trigger match ───────────────────────────────────────────
    for persona_key, triggers in WAKE_TRIGGERS.items():
        for trigger in triggers:
            if trigger in t:
                # Strip the matched trigger; remainder is the inline query.
                trailing = t.replace(trigger, "", 1).strip()
                trailing = re.sub(r'^[,\-\s]+', '', trailing)
                logger.debug("Exact wake '%s' → persona=%s, trailing='%s'",
                             trigger, persona_key, trailing)
                return persona_key, trailing

    # ── Pass 2: Fuzzy token-level match ──────────────────────────────────────
    words = t.split()
    if not words:
        return None

    # Only examine early tokens (position 0, 1, 2) to avoid false positives
    # in the middle of unrelated sentences (e.g. "that was smart of you").
    check_up_to = min(3, len(words))

    for i, raw_word in enumerate(words[:check_up_to]):
        # Strip punctuation from token before comparing (handles "sweety," etc.)
        token = re.sub(r'[^\w]', '', raw_word)
        if not token:
            continue

        # Skip known greeting words — they're not wake names
        if token in _GREETING_WORDS:
            continue

        for canonical, persona_key in _WAKE_TARGETS.items():
            # Length guard: token must be at least as long as the canonical
            # name. This blocks "smart" (5) from matching "smarty" (6).
            if len(token) < len(canonical):
                continue

            ratio = difflib.SequenceMatcher(None, token, canonical).ratio()
            if ratio >= _FUZZY_THRESHOLD:
                trailing_words = words[i + 1:]
                trailing = " ".join(trailing_words).strip()
                trailing = re.sub(r'^[,\-\s]+', '', trailing)
                logger.debug(
                    "Fuzzy wake: '%s' → '%s' (ratio=%.2f), trailing='%s'",
                    token, canonical, ratio, trailing,
                )
                return persona_key, trailing

    return None


# ═════════════════════════════════════════════════════════════════════════════
# Classifier
# ═════════════════════════════════════════════════════════════════════════════

class IntentClassifier:
    """
    Stateless classifier. Groq client injected lazily via pipeline to avoid
    circular imports and keep startup fast.
    """

    def __init__(self):
        self._llm = None   # set by pipeline after init

    def set_llm(self, llm):
        """Pipeline calls this after creating GroqClient."""
        self._llm = llm

    # ── Public API ────────────────────────────────────────────────────────────

    def classify(self, text: str) -> tuple[str, str]:
        """
        Returns (Intent.*, payload).

        For WAKE:
          payload = "persona_key"              — plain wake (no inline query)
          payload = "persona_key|inline_query" — wake with a trailing question

        For COMMAND, payload is the command_tag string.
        For all others, payload is the lowered raw text.
        """
        t = text.strip().lower()

        # ── L1a: Wake word (fuzzy) ────────────────────────────────────────────
        result = fuzzy_wake_match(t)
        if result:
            persona_key, trailing = result
            payload = f"{persona_key}|{trailing}" if trailing else persona_key
            logger.info("L1 WAKE → persona=%s  trailing='%s'", persona_key, trailing)
            return Intent.WAKE, payload

        # ── L1b: Exit ─────────────────────────────────────────────────────────
        if any(kw in t for kw in _EXIT):
            return Intent.EXIT, t

        # ── L1c: Command (feature open / navigation) ──────────────────────────
        for keywords, tag in _CMD_MAP:
            if any(kw in t for kw in keywords):
                logger.info("L1 COMMAND match → tag=%s  text='%s'", tag, t)
                return Intent.COMMAND, tag

        # ── L1d: Filter number select ─────────────────────────────────────────
        num = _extract_filter_number(t)
        if num is not None:
            tag = f"filter_num:{num}"
            logger.info("L1 FILTER NUM → %s  text='%s'", tag, t)
            return Intent.COMMAND, tag

        # ── L2: Groq classifier ───────────────────────────────────────────────
        intent = self._l2_classify(text)
        logger.info("L2 Groq classify → %s  text='%s'", intent, t[:60])
        return intent, t

    # ── Internal ──────────────────────────────────────────────────────────────

    def _l2_classify(self, text: str) -> str:
        """Ask Groq whether query needs live data or is general knowledge."""
        if self._llm is None:
            # No LLM yet — default to GENERAL (safe fallback)
            return Intent.GENERAL

        try:
            prompt = _CLASSIFY_PROMPT.format(query=text)
            raw = self._llm.chat(
                prompt,
                system_prompt="You are a one-word classifier. Reply REALTIME or GENERAL only.",
                max_tokens=5,
            ).strip().upper()
            logger.debug("L2 raw response: '%s'", raw)
            if "REALTIME" in raw:
                return Intent.REALTIME
        except Exception as exc:
            logger.warning("L2 classify failed (%s) — falling back to GENERAL", exc)

        return Intent.GENERAL

    # ── Game extraction helper ────────────────────────────────────────────────

    def extract_game_from_tag(self, tag: str) -> str | None:
        """Extract game_id from a 'game:xxx' command tag."""
        if tag.startswith("game:"):
            return tag[5:]
        return None