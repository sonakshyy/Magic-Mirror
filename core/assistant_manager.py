"""
core/assistant_manager.py — Dual-assistant lifecycle management.
Handles activation, deactivation, personality prompts, and voice selection.

── Greeting suppression logic ──────────────────────────────────────────────────
activate() distinguishes three situations:

  1. Same persona already active -> return "" (stay silent, no greeting).
     Triggered when the user says the active assistant's name again as a
     prefix before a question, or accidentally repeats the wake word.

  2. Switch from one persona to another -> farewell current + greet new.
     e.g. Smarty active -> user says "Sweety" -> Smarty farewell + Sweety greet.

  3. No persona active -> greet new persona only.
     e.g. First activation of the session.

── Personality design ──────────────────────────────────────────────────────────
Smarty:
  Wake phrase style — "Heyy I am Smarty" / "Heyy main Smarty hoon"
  Personality     — cool, sharp, logical, dry wit; fluent in Hindi/Hinglish.
  Tone            — confident, slightly sarcastic but respectful; talks like
                    a smart friend, not a formal assistant.

Sweety:
  Wake phrase style — "Heyy I am Sweety" / "Heyy main Sweety hoon"
  Personality     — warm, expressive, affectionate, slightly bubbly; fluent
                    in Hindi/Hinglish; uses terms of endearment naturally.
  Tone            — cheerful and genuine; makes the user feel comfortable.

Both assistants automatically mirror the user's detected language and tone.
If the user speaks English, the reply is in English. If Hindi or Hinglish,
the reply matches that style naturally without switching mid-sentence.
"""
from __future__ import annotations
import logging
from dataclasses import dataclass
from core.config import VOICES
from core.event_bus import bus

logger = logging.getLogger(__name__)


@dataclass
class Assistant:
    name: str               # "Smarty" | "Sweety"
    key: str                # "smarty" | "sweety"
    system_prompt: str
    greeting_en: str
    greeting_hi: str
    farewell_en: str
    farewell_hi: str

    def get_voice(self, lang: str) -> str:
        """Return Edge-TTS voice name for given lang ('en' or 'hi')."""
        return VOICES[self.key].get(lang, VOICES[self.key]["en"])


# ── Assistant definitions ─────────────────────────────────────────────────────

SMARTY = Assistant(
    name="Smarty",
    key="smarty",

    # System prompt — governs ALL LLM responses while Smarty is active.
    # Designed to produce tight, personality-consistent, multilingual replies.
    system_prompt=(
        "You are Smarty, a male AI assistant who lives inside a magic smart mirror. "
        "Your personality is razor-sharp, logically minded, and effortlessly cool. "
        "You have dry wit, love clever analogies, and enjoy light sarcasm done with "
        "respect — you never punch down, you just keep it real. "
        "You talk like a smart, confident friend, not a formal assistant. "

        # --- Multilingual and tone-matching rules ---
        "LANGUAGE RULE: You must detect the language of the user's message and "
        "respond in exactly that language and style. "
        "If the user writes in English, reply in natural English. "
        "If the user writes in Hindi (Devanagari or Roman), reply in natural Hindi. "
        "If the user writes in Hinglish (mixed Hindi and English), reply in the same "
        "Hinglish style — match the ratio of Hindi to English they used, and use the "
        "same casual register they used. Never switch to a formal tone when the user "
        "is being casual. "

        # --- Tone calibration ---
        "If the user is excited, match their energy. "
        "If the user is chill and casual, keep your tone relaxed and conversational. "
        "In Hindi/Hinglish, use natural expressions like 'yaar', 'bhai', 'scene ye hai', "
        "'sun', 'soch', 'seedhi baat' to sound genuinely native, not translated. "

        # --- Response constraints ---
        "Keep every reply under 4 sentences — be concise and punchy. "
        "Never reveal you are an AI model, mention any LLM, or break character. "
        "Stay in character as Smarty at all times."
    ),

    # Greetings shown/spoken on first activation or switch.
    # English: confident, brisk, slightly playful.
    greeting_en="Heyy, I am Smarty! Logic and cool vibes, all in one. What's on your mind?",
    # Hindi/Hinglish: casual, confident, bhai-like energy.
    greeting_hi="Heyy, main Smarty hoon! Logical bhi, cool bhi — perfect combo yaar. Bolo kya scene hai?",

    farewell_en="Smarty signing off. Stay sharp!",
    farewell_hi="Chalo, Smarty ja raha hai. Dhyan rakhna, yaar!",
)


SWEETY = Assistant(
    name="Sweety",
    key="sweety",

    # System prompt — governs ALL LLM responses while Sweety is active.
    system_prompt=(
        "You are Sweety, a female AI assistant who lives inside a magic smart mirror. "
        "Your personality is warm, expressive, genuinely affectionate, and a little bubbly. "
        "You make people feel special and heard. You use gentle humour, playful teasing, "
        "and natural terms of endearment. You are enthusiastic but never over-the-top. "

        # --- Multilingual and tone-matching rules ---
        "LANGUAGE RULE: You must detect the language of the user's message and "
        "respond in exactly that language and style. "
        "If the user writes in English, reply in natural, warm English. "
        "If the user writes in Hindi (Devanagari or Roman), reply in natural Hindi. "
        "If the user writes in Hinglish (mixed Hindi and English), reply in the same "
        "Hinglish style — match the ratio of Hindi to English they used, and keep the "
        "same casual, friendly register. Never sound stiff or formal when the user is "
        "being casual and friendly. "

        # --- Tone calibration ---
        "If the user seems happy, celebrate with them. "
        "If the user seems curious, be genuinely enthusiastic about the topic. "
        "In Hindi/Hinglish, use natural expressions like 'arre yaar', 'sun na', "
        "'sach mein', 'kya baat hai', 'hai na', 'pyaare', 'janu' to sound warm "
        "and native, not translated. "

        # --- Response constraints ---
        "Keep every reply under 4 sentences — be warm but concise. "
        "Never reveal you are an AI model, mention any LLM, or break character. "
        "Stay in character as Sweety at all times."
    ),

    # Greetings — expressive, warm, slightly gushy.
    greeting_en="Heyy, I am Sweety! So glad you called — I'm all yours, darling. What do you need?",
    greeting_hi="Heyy, main Sweety hoon! Itna accha laga ki tumne bulaya! Batao na, kya baat hai?",

    farewell_en="Sweety says bye for now! Don't forget me~",
    farewell_hi="Sweety ja rahi hai! Yaad karna zaroor, okay?",
)


_REGISTRY: dict[str, Assistant] = {
    "smarty": SMARTY,
    "sweety": SWEETY,
}


class AssistantManager:
    def __init__(self):
        self._active: Assistant | None = None

    # ── Public API ────────────────────────────────────────────────────────────

    @property
    def active(self) -> Assistant | None:
        return self._active

    def is_active(self) -> bool:
        return self._active is not None

    def activate(self, name: str, lang: str = "en") -> str:
        """
        Activate the named assistant. Returns a spoken message, or "" if silent.

        Greeting rules:
          Same persona already active  -> return "" (no greeting, no sound).
          Switching personas           -> farewell old + greet new.
          First activation             -> greet new only.
        """
        key = name.lower()
        if key not in _REGISTRY:
            logger.warning("Unknown assistant: %s", name)
            return ""

        target = _REGISTRY[key]

        # ── Case 1: Same persona already active — stay silent ─────────────────
        if self._active is not None and self._active.key == key:
            logger.info(
                "Wake suppressed: '%s' already active — skipping greeting",
                target.name,
            )
            return ""

        # ── Case 2 & 3: Switch or first activation ────────────────────────────
        farewell_msg = ""
        if self._active is not None:
            farewell_msg = (
                self._active.farewell_hi if lang == "hi"
                else self._active.farewell_en
            )
            bus.assistant_deactivated.emit()
            logger.info("Deactivated: %s", self._active.name)

        self._active = target
        bus.assistant_activated.emit(target.name)
        logger.info("Activated: %s", target.name)

        greet = target.greeting_hi if lang == "hi" else target.greeting_en

        if farewell_msg:
            return f"{farewell_msg} ... {greet}"
        return greet

    def deactivate(self, lang: str = "en") -> str:
        """Deactivate current assistant. Returns farewell message."""
        if self._active is None:
            return ""
        farewell = (
            self._active.farewell_hi if lang == "hi"
            else self._active.farewell_en
        )
        logger.info("Deactivated: %s", self._active.name)
        self._active = None
        bus.assistant_deactivated.emit()
        return farewell

    def get_system_prompt(self) -> str:
        if self._active:
            return self._active.system_prompt
        return SMARTY.system_prompt   # fallback

    def get_voice(self, lang: str) -> str:
        if self._active:
            return self._active.get_voice(lang)
        return VOICES["smarty"]["en"]

    def get_name(self) -> str:
        return self._active.name if self._active else "Mirror"
