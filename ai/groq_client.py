"""
ai/groq_client.py — Groq chat completions wrapper.

Two public methods:
  chat()                 — standard single-turn, returns answer string.
  chat_with_confidence() — returns (answer, is_confident: bool).
                           Groq self-rates its confidence; the pipeline uses
                           this to decide whether to fall back to web search.

── Multilingual tone-matching instructions ──────────────────────────────────────
Both the confidence system prompt and the synthesis prompt now include explicit
language and tone-matching instructions. This ensures that even when Groq is
called with web-search context or a confidence wrapper, the final response still
mirrors the user's detected language (English / Hindi / Hinglish) and matches
the persona's personality style naturally.

The instructions reinforce what is already in AssistantManager.system_prompt —
having them in both places makes the tone consistency resilient to context-window
pressure on long conversations.
"""
from __future__ import annotations

import logging
import re

from groq import Groq
from core.config import GROQ_API_KEY, GROQ_MODEL

logger = logging.getLogger(__name__)

# ── Shared language instruction injected into every call ─────────────────────
# Kept short so it does not eat too much of the context window.
_LANG_RULE = (
    "LANGUAGE RULE: Detect the language of the user's message (English, Hindi, "
    "or Hinglish) and respond in exactly that language and tone. "
    "If the user is casual, match that register. "
    "If Hinglish, match their exact Hindi-to-English ratio."
)

# ── Confidence-check wrapper prompt ──────────────────────────────────────────
_CONFIDENCE_SYSTEM = f"""\
You are a smart mirror assistant. Answer the user's question.

{_LANG_RULE}

CONFIDENCE RULE:
- Start your reply with [CONFIDENT] if you are sure your answer is accurate and up-to-date.
- Start your reply with [UNSURE] if the answer might be outdated, very specific/local,
  or you don't have reliable knowledge about it (e.g. current office holders, local
  institutions, recent events, niche facts, specific people's current roles).

After the confidence tag, give your answer naturally. Example:
[CONFIDENT] The Eiffel Tower is 330 metres tall.
[UNSURE] I'm not certain who currently holds that position.\
"""


class GroqClient:

    def __init__(self):
        if not GROQ_API_KEY:
            logger.warning("GROQ_API_KEY not set — LLM calls will fail.")
        self._client = Groq(api_key=GROQ_API_KEY)

    # ── Standard chat ─────────────────────────────────────────────────────────

    def chat(
        self,
        user_message: str,
        system_prompt: str = "",
        max_tokens: int = 300,
        temperature: float = 0.7,
    ) -> str:
        """Single-turn chat. Never raises — returns error string on failure."""
        messages = self._build_messages(system_prompt, user_message)
        try:
            completion = self._client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            reply = completion.choices[0].message.content.strip()
            logger.debug("LLM reply (%d chars): %s", len(reply), reply[:80])
            return reply
        except Exception as exc:
            logger.error("Groq API error: %s", exc)
            return "Sorry, I couldn't connect right now. Please try again."

    # ── Confidence-aware chat ─────────────────────────────────────────────────

    def chat_with_confidence(
        self,
        user_message: str,
        system_prompt: str = "",
        max_tokens: int = 300,
    ) -> tuple[str, bool]:
        """
        Returns (answer_text, is_confident).

        Groq prefixes its reply with [CONFIDENT] or [UNSURE].
        The tag is stripped before returning the answer.
        If is_confident is False, the pipeline falls back to web search.
        """
        combined_system = f"{system_prompt}\n\n{_CONFIDENCE_SYSTEM}".strip()
        messages = self._build_messages(combined_system, user_message)

        try:
            completion = self._client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.4,
            )
            raw = completion.choices[0].message.content.strip()
            logger.debug("Confidence reply: %s", raw[:100])
            return self._parse_confidence(raw)

        except Exception as exc:
            logger.error("Groq confidence chat error: %s", exc)
            return "Sorry, I couldn't connect right now.", False

    # ── Synthesis-only call (for realtime / search-backed answers) ───────────

    def synthesize_from_context(
        self,
        user_question: str,
        web_context: str,
        lang: str = "en",
        max_tokens: int = 350,
    ) -> str:
        """
        Given a user question and raw web-scraped context, extract and rephrase
        the specific answer — not a dump of the context.

        The system prompt enforces synthesis over repetition AND injects the
        language/tone rule so the response always matches the user's language.
        """
        lang_instruction = "Hindi or Hinglish" if lang == "hi" else "English"

        system = (
            "You are a smart mirror assistant. You have been given web search results. "
            "Your job is to READ the context carefully and answer the user's SPECIFIC question. "
            f"{_LANG_RULE} "
            "Rules:\n"
            "1. Answer the EXACT question asked — do not summarise all the context.\n"
            "2. Extract only the relevant fact(s) from the context.\n"
            "3. Speak naturally in 1-3 sentences like a human assistant.\n"
            f"4. Respond in {lang_instruction}.\n"
            "5. Never say 'according to search results', 'the context says', or mention URLs.\n"
            "6. If the context does not contain the answer, say so honestly."
        )

        prompt = (
            f"User question: {user_question}\n\n"
            f"Web context (freshly fetched):\n{web_context}\n\n"
            "Now answer the user's question using the context above."
        )

        messages = self._build_messages(system, prompt)
        try:
            completion = self._client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.3,
            )
            reply = completion.choices[0].message.content.strip()
            logger.debug("Synthesis reply: %s", reply[:100])
            return reply
        except Exception as exc:
            logger.error("Groq synthesis error: %s", exc)
            return "I found some information but had trouble summarising it. Please try again."

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _build_messages(system_prompt: str, user_message: str) -> list[dict]:
        msgs = []
        if system_prompt:
            msgs.append({"role": "system", "content": system_prompt})
        msgs.append({"role": "user", "content": user_message})
        return msgs

    @staticmethod
    def _parse_confidence(raw: str) -> tuple[str, bool]:
        """Strip [CONFIDENT]/[UNSURE] tag and return (clean_text, is_confident)."""
        confident = True
        text = raw

        if raw.upper().startswith("[CONFIDENT]"):
            text = raw[len("[CONFIDENT]"):].strip()
            confident = True
        elif raw.upper().startswith("[UNSURE]"):
            text = raw[len("[UNSURE]"):].strip()
            confident = False
        else:
            lower = raw.lower()
            uncertainty_signals = [
                "i'm not sure", "i don't know", "i cannot confirm",
                "i'm unsure", "not certain", "may have changed",
                "might be outdated", "my knowledge", "as of my",
                "i don't have", "i lack", "cannot verify",
            ]
            if any(sig in lower for sig in uncertainty_signals):
                confident = False

        logger.debug("Confidence parsed: confident=%s  text='%s'", confident, text[:60])
        return text, confident
