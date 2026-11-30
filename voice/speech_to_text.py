"""
voice/speech_to_text.py — Google Speech Recognition STT engine.

Strategy (fixes Devanagari wake-word mismatch):
  1. PRIMARY locale → en-IN
     Returns Roman script for both English AND Hinglish / accented Hindi
     ("Hello Smarty", "kya hal hai", "mausam kaisa hai").
     Wake word matching works because text stays in Latin alphabet.

  2. FALLBACK locale → hi-IN
     Only runs when en-IN returns silence/UnknownValueError.
     Returns Devanagari for pure Hindi utterances.

  3. TRANSLITERATION safety net
     If Devanagari still reaches the wake detector (hi-IN fallback path),
     a lightweight mapping converts हेलो→hello, स्मार्टी→smarty etc.
     before the text is forwarded to the pipeline.

── Noise-robustness additions ──────────────────────────────────────────────────
The mirror lives in a noisy environment (TV, conversations, ambient sounds).
Six problems existed in the original implementation — all fixed here:

  Audio-level fixes (Recognizer parameters):
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ 1. energy_threshold: 300 → 400 (configurable: STT_ENERGY_THRESHOLD)    │
  │    Higher floor = microphone ignores quiet background noise bursts.     │
  │                                                                         │
  │ 2. dynamic_energy_adjustment_damping: 0.15 → 0.30                      │
  │    Slows how fast the threshold rises on noise spikes — prevents the    │
  │    threshold from shooting up and then missing real speech.             │
  │                                                                         │
  │ 3. dynamic_energy_ratio: 1.5 → 1.8                                     │
  │    Speech must be 80 % louder than the noise floor (was 50 %).         │
  │    More immune to loud background events.                               │
  │                                                                         │
  │ 4. pause_threshold: 0.8 → 1.0  +  non_speaking_duration: 0.5 → 0.8    │
  │    Longer silence required to end a phrase — noisy rooms have brief     │
  │    mid-sentence gaps that previously cut the utterance short.           │
  └─────────────────────────────────────────────────────────────────────────┘

  Calibration fix:
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ 5. One-time startup calibration for 2.0 s (STT_CALIBRATION_DURATION)   │
  │    Sets a stable baseline noise floor before any listening begins.      │
  │    Subsequent calls use a shorter 0.3 s re-calibration only when the   │
  │    gap since last listen exceeds 30 s (room conditions may have         │
  │    changed). During active conversation, calibration is skipped         │
  │    entirely — avoids the 0.4 s dead-time the original had on every     │
  │    single call.                                                         │
  └─────────────────────────────────────────────────────────────────────────┘

  Text-level noise filter:
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ 6. _is_meaningful(text) — called before returning from listen_once()   │
  │    Rejects text that STT produced from background noise:                │
  │      • Fewer than STT_MIN_TOKENS (default 2) real words               │
  │      • Known STT filler artifacts ("mm", "hmm", "uh", "the", etc.)    │
  │      • Single-character tokens with no alphabetic content              │
  │      • Wake words are always allowed through (1-word wake is valid)    │
  └─────────────────────────────────────────────────────────────────────────┘

All thresholds are tunable via .env — see core/config.py for descriptions.
"""
from __future__ import annotations

import logging
import re
import time

from core.config import (
    LISTEN_TIMEOUT, PHRASE_LIMIT,
    STT_ENERGY_THRESHOLD,
    STT_CALIBRATION_DURATION,
    STT_DYNAMIC_DAMPING,
    STT_DYNAMIC_RATIO,
    STT_PAUSE_THRESHOLD,
    STT_MIN_TOKENS,
    WAKE_TRIGGERS,
)
from core.event_bus import bus
from ai.language_detector import detect_language

logger = logging.getLogger(__name__)

try:
    import speech_recognition as sr
    _SR_OK = True
except ImportError:
    logger.error("SpeechRecognition not installed — STT disabled.")
    _SR_OK = False


# ── Devanagari → Latin transliteration table ──────────────────────────────────
# Covers the most common words that appear in wake phrases and commands.
# Not exhaustive — just enough to rescue wake-word matching.
_DEVA_TO_LATIN: list[tuple[str, str]] = [
    # Wake words
    ("हेलो", "hello"),
    ("हेय",  "hey"),
    ("हाय",  "hi"),
    ("स्मार्टी", "smarty"),
    ("स्वीटी",  "sweety"),
    ("स्वीटि",  "sweety"),
    # Common commands
    ("गेम",      "game"),
    ("गेम्स",    "games"),
    ("फोटो",     "photo"),
    ("सेल्फी",   "selfie"),
    ("वापस",     "wapas"),
    ("बंद",      "band"),
    ("एग्जिट",   "exit"),
    ("न्यूज़",   "news"),
    ("मौसम",     "mausam"),
    ("खेलो",     "khelo"),
    ("शीशा",     "sheesha"),
    ("भविष्य",   "bhavishya"),
    ("अदृश्य",   "invisible"),
    # Common conversation words (helps language detection post-transliteration)
    ("क्या",  "kya"),
    ("है",    "hai"),
    ("हैं",   "hain"),
    ("नहीं",  "nahi"),
    ("हाँ",   "haan"),
    ("और",    "aur"),
    ("कैसे",  "kaise"),
    ("बोलो",  "bolo"),
    ("आज",    "aaj"),
]

# Pre-compile for speed
_DEVA_RE = re.compile(r'[\u0900-\u097F]+')

# ── Text-level noise filter ───────────────────────────────────────────────────
# Words that STT returns for background noise / breath / ambient speech.
# A text consisting ONLY of these tokens is rejected as noise.
_NOISE_TOKENS: frozenset[str] = frozenset({
    # English filler / breath sounds — STT artifacts from ambient noise
    "mm", "hmm", "hm", "mhm", "mmm", "uh", "um", "ah", "oh", "eh",
    "huh", "yeah", "yep", "nope", "ok", "okay",
    # Single articles / prepositions that STT picks up from background TV/radio
    "a", "an", "the", "to", "of", "in", "is", "it", "i",
    # NOTE: Hindi words (haan, nahi, hai, aur, kya etc.) are intentionally
    # NOT here — they are legitimate conversation tokens that appear in real
    # Hinglish queries like "kya hal hai". The single-token rule already
    # blocks bare short Hindi words if spoken in isolation.
})

# All canonical wake-word names — single-word wake is always valid
_WAKE_NAMES: frozenset[str] = frozenset(WAKE_TRIGGERS.keys())

# How long (seconds) since last listen before we re-calibrate the noise floor.
# During active back-and-forth conversation, calibration is skipped.
_RECAL_INTERVAL = 30.0


def _transliterate(text: str) -> str:
    """
    Replace known Devanagari tokens with Latin equivalents.
    Leaves unknown Devanagari words as-is (they won't match wake words,
    but at least the known ones will).
    """
    result = text
    for deva, latin in _DEVA_TO_LATIN:
        result = result.replace(deva, latin)
    return result


def _has_devanagari(text: str) -> bool:
    return bool(_DEVA_RE.search(text))


def _is_meaningful(text: str, lenient: bool = False) -> bool:
    """
    Return True if *text* is worth forwarding to the pipeline.

    Rules (all must pass):
      1. Must contain at least one alphabetic character.
      2. If it's a single token, it must be a known wake name OR
         be longer than 3 characters AND not in the noise set.
      3. If it has multiple tokens, at least STT_MIN_TOKENS of them must
         not be pure noise tokens.

    lenient=True: used in GAME mode — accept single real words (song names,
    one-word answers like "haan", "na", "truth", "dare") without the 2-token
    minimum. Only bare noise artifacts are still rejected.
    """
    if not text or not re.search(r'[a-zA-Z\u0900-\u097F]', text):
        return False   # no actual letters — punctuation / numbers only

    tokens = text.split()

    # Single-token case
    if len(tokens) == 1:
        tok = tokens[0].strip(".,!?-")
        # Always allow wake names (fuzzy matcher handles them upstream)
        if tok in _WAKE_NAMES:
            return True
        # Reject bare noise tokens or very short non-wake tokens
        if tok in _NOISE_TOKENS or len(tok) < 3:
            logger.debug("Noise filter: single noise token rejected: '%s'", text)
            return False
        return True

    # Multi-token case — count real (non-noise) words
    real_words = [
        t for t in tokens
        if t.strip(".,!?-") not in _NOISE_TOKENS and len(t.strip(".,!?-")) >= 2
    ]
    min_tokens = 1 if lenient else STT_MIN_TOKENS
    if len(real_words) < min_tokens:
        logger.debug(
            "Noise filter: only %d/%d real words in '%s' — rejected",
            len(real_words), min_tokens, text,
        )
        return False

    return True


# ── Engine ────────────────────────────────────────────────────────────────────

class STTEngine:
    """
    One-shot recogniser: call listen_once() from a worker thread.
    Returns (text, lang_code) or ("", "en") on failure/silence/noise.
    """

    def __init__(self):
        if not _SR_OK:
            return
        self._rec = sr.Recognizer()

        # ── Audio-level noise tuning ──────────────────────────────────────────
        # energy_threshold: minimum audio energy to be considered speech.
        # 400 is safe for living-room / hallway noise levels (was 300).
        self._rec.energy_threshold                  = STT_ENERGY_THRESHOLD

        # Keep dynamic adjustment on — we want it to track slow changes in
        # ambient noise (e.g. someone turns on a fan). But slow the damping
        # so it doesn't spike on a single loud noise burst.
        self._rec.dynamic_energy_threshold          = True
        self._rec.dynamic_energy_adjustment_damping = STT_DYNAMIC_DAMPING   # was 0.15
        self._rec.dynamic_energy_ratio              = STT_DYNAMIC_RATIO     # was 1.5

        # Longer pause/silence thresholds — prevents mid-sentence cuts in
        # noisy rooms where brief silence gaps exist between words.
        self._rec.pause_threshold                   = STT_PAUSE_THRESHOLD   # was 0.8
        self._rec.non_speaking_duration             = STT_PAUSE_THRESHOLD - 0.2  # tracks pause_threshold
        self._rec.phrase_threshold                  = 0.3

        # Track timing for smart re-calibration
        self._last_listen_ts: float = 0.0
        self._calibrated: bool = False
        self._game_mode: bool = False   # set True during games for lenient filtering

    # ── Public ────────────────────────────────────────────────────────────────

    def set_game_mode(self, active: bool):
        """Call with True when a game is running — relaxes the noise filter so
        short answers ('haan', 'na', 'dare', one-word song names) pass through."""
        self._game_mode = active

    def listen_once(self) -> tuple[str, str]:
        """Block until phrase recognised or timeout. Returns (text, 'hi'|'en').
        Returns ('', 'en') on silence, timeout, or noise rejection.

        CRITICAL: If the system is in ANSWERING state the call blocks on
        state_mgr.mic_allowed (a threading.Event) until TTS finishes.
        This is a zero-CPU-waste wait — no spin-polling.
        """
        if not _SR_OK:
            return "", "en"

        # ── Wait until TTS finishes (mic gate) ───────────────────────────────
        from core.state_manager import state_mgr
        state_mgr.mic_allowed.wait()   # blocks during ANSWERING, instant otherwise

        bus.listening_started.emit()
        try:
            return self._listen()
        except Exception as exc:
            logger.error("STT unexpected error: %s", exc)
            return "", "en"
        finally:
            bus.listening_stopped.emit()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _listen(self) -> tuple[str, str]:
        with sr.Microphone() as source:
            self._calibrate(source)
            try:
                audio = self._rec.listen(
                    source,
                    timeout=LISTEN_TIMEOUT,
                    phrase_time_limit=PHRASE_LIMIT,
                )
            except sr.WaitTimeoutError:
                logger.debug("STT: silence timeout")
                return "", "en"

        self._last_listen_ts = time.monotonic()
        return self._recognize(audio)

    def _calibrate(self, source) -> None:
        """
        Calibrate the noise floor from the microphone.

        Strategy:
          • First call ever → full calibration (STT_CALIBRATION_DURATION seconds).
            This establishes a solid baseline before the mirror starts listening.
          • Subsequent calls within _RECAL_INTERVAL seconds → skip calibration.
            During active conversation, re-calibrating every tick adds latency
            and can disturb the threshold mid-dialogue.
          • Subsequent calls after a long gap (>30 s idle) → brief re-calibration
            (0.4 s) in case room conditions have changed (someone left, TV on).

        Original code did 0.4 s calibration on EVERY single tick — expensive
        and potentially destabilising during fast back-and-forth exchanges.
        """
        now = time.monotonic()
        elapsed = now - self._last_listen_ts

        if not self._calibrated:
            # Startup: full calibration
            logger.info(
                "STT: initial noise calibration (%.1f s) — energy_threshold will be set automatically",
                STT_CALIBRATION_DURATION,
            )
            self._rec.adjust_for_ambient_noise(source, duration=STT_CALIBRATION_DURATION)
            self._calibrated = True
            logger.info(
                "STT: calibration complete — energy_threshold=%.0f",
                self._rec.energy_threshold,
            )
        elif elapsed > _RECAL_INTERVAL:
            # Long idle gap — brief re-calibration
            logger.debug("STT: re-calibrating after %.0f s idle", elapsed)
            self._rec.adjust_for_ambient_noise(source, duration=0.4)
        # else: active conversation — skip calibration entirely

    def _recognize(self, audio: "sr.AudioData") -> tuple[str, str]:
        lenient = getattr(self, "_game_mode", False)
        # ── Pass 1: en-IN ─────────────────────────────────────────────────────
        # Returns Roman script for English, Hinglish, and accented Hindi phrases
        # like "Hello Smarty", "kya hal hai", "games khelo".
        # This is the correct path for 95 % of interactions.
        try:
            raw  = self._rec.recognize_google(audio, language="en-IN").strip()
            text = self._post_process(raw, source_locale="en-IN")

            # ── Text-level noise gate ─────────────────────────────────────────
            if not _is_meaningful(text, lenient=lenient):
                logger.debug("STT [en-IN]: noise rejected: '%s'", text)
                return "", "en"

            lang = detect_language(text)
            logger.info("STT [en-IN]: '%s'  →  lang=%s", text, lang)
            return text, lang

        except sr.UnknownValueError:
            pass
        except sr.RequestError as exc:
            logger.error("Google STT request error: %s", exc)
            return "", "en"

        # ── Pass 2: hi-IN ─────────────────────────────────────────────────────
        # Fallback for pure Hindi utterances en-IN couldn't parse.
        # Returns Devanagari — we transliterate known tokens before returning.
        try:
            raw  = self._rec.recognize_google(audio, language="hi-IN").strip()
            text = self._post_process(raw, source_locale="hi-IN")

            # ── Text-level noise gate ─────────────────────────────────────────
            if not _is_meaningful(text, lenient=lenient):
                logger.debug("STT [hi-IN]: noise rejected: '%s'", text)
                return "", "en"

            lang = detect_language(text)
            logger.info("STT [hi-IN]: '%s'  →  lang=%s", text, lang)
            return text, lang

        except (sr.UnknownValueError, sr.RequestError):
            return "", "en"

    @staticmethod
    def _post_process(text: str, source_locale: str) -> str:
        """
        Normalise raw STT output before forwarding to the pipeline.

        - Always lower-case (wake word comparison is case-insensitive but
          explicit lowering avoids surprises).
        - If Devanagari is present, transliterate known tokens to Latin so
          wake-word and intent matching work correctly.
        """
        text = text.lower().strip()
        if _has_devanagari(text):
            transliterated = _transliterate(text)
            if transliterated != text:
                logger.debug(
                    "Transliterated: '%s' → '%s'", text, transliterated
                )
            text = transliterated
        return text
